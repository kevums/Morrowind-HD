# ADR-0329: Defer fixed UI until both stereo world eyes finish

- Status: accepted; RPCS3 and physical frame-packed function validated, performance rejected
- Date: 2026-09-02
- Work package: WP-1206

## Context

WP-1205 produced distinct left and right world images, but its fixed HUD was
only visible in the left eye. OpenMW's PS3 MyGUI path emits one full-surface UI
traversal between the two brute-force world traversals. Sending that UI to both
eye targets immediately allowed the later right-eye world traversal to overwrite
the right-eye copy.

The first deferred implementation retained 64 packets and failed closed on the
65th packet. Expanding the packet queue exposed a second lifetime boundary: a
live menu frame used 98 distinct MyGUI geometry arrays, while the UI bridge kept
only 64 geometry resources resident. Eviction invalidated 34 already-accepted
packets before end-of-frame replay.

## Decision

When stereo routing is active, accept `UiTextured` packets into a fixed-capacity
256-packet backend array. After both perspective traversals complete,
`endWorldFrame` replays each packet as zero-disparity `FixedUi` to both eye
surfaces before textures are cleared and the retirement fence is emitted. The
mono path continues to submit UI immediately.

Keep 128 MyGUI geometry entries resident and reserve the same number of backend
UI geometry slots. Increase the lightweight backend geometry table from 512 to
576 entries so the existing 448-slot world allowance is unchanged. Texture
residency remains unchanged. Queue overflow rejects the packet and clears the
deferred range rather than rendering an incomplete stereo HUD.

The runtime trace records deferred packets, successful flushes, flush count,
per-eye UI draws, and queue overflows. The RPCS3 gate additionally compares
high-contrast HUD candidates in the bottom quarter of both eye images.

## Consequences

WP1206 evidence records 2,702 packets deferred and 2,702 flushed, 2,702 UI draws
per eye, zero queue overflows, and 99.93 percent fixed-UI correspondence. The
world still draws independently in both eyes, retains 108 paged objects, and
keeps 17,604,608 bytes available against the 12 MiB floor.

The queue costs bounded main memory and each fixed UI batch is submitted twice,
which is required for independent eye targets. There is no extra UI render
target or full-screen copy. A later optimization may coalesce compatible MyGUI
batches, but it must preserve packet order, zero disparity, and the lossless
deferred/flushed invariant.

The WP1206 v2.19 hardware run made the television enter frame-packed 3D, kept
the HUD correct in both eyes, and produced acceptable default world depth. It
therefore closes the functional HDMI and fixed-UI questions. The same run
reported very slow land and distant-object loading and unacceptable overall
frame cadence. No numeric frame rate was supplied, so the 30-pair minimum is
still unverified and performance acceptance explicitly failed.

## Revisit trigger

Revisit if a production screen exceeds 128 simultaneous UI geometry resources
or 256 deferred packets, if physical PS3 memory drops below the 12 MiB floor, or
if hardware capture shows HUD disparity, missing UI, cross-eye filtering, or
less than 30 stereo pairs per second.
