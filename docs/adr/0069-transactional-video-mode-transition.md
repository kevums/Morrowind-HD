# ADR-0069: Make PS3 video-mode transitions transactional

- Status: accepted for source integration; physical handoff pending
- Date: 2026-08-20
- Work package: WP-655

## Context

WP-650 made shutdown restoration capacity-aware, but startup still configured
the requested output mode before allocating and registering buffers sized for
that mode. RPCS3 tolerated that order. A physical display controller can keep
scanning the pre-game pair during a blocking `videoConfigure`, so moving from
720p to 1080p or to the 1470-row frame-packed surface can make the active mode
read beyond those allocations.

Frame-packed output adds a second hazard. PSL1GHT requires an ordinary
1280x720 transition before `VIDEO_RESOLUTION_720_3D_FRAME_PACKING` when the
incoming mode is not already the 720p baseline. Both the incoming scanout and
that bridge need a complete registered buffer pair until the final mode is
confirmed.

The physical attachment received during this work is a 990-byte WP-530 coarse
startup trace. Its latest launch reaches sequence 6, renderer handoff, but it
contains none of WP-625's 32 paired call checkpoints. It therefore cannot
localize the console's black-screen/XMB return and does not authorize replacing
the WP-625 hardware diagnostic.

## Decision

Split renderer startup into three explicit stages:

1. Query the incoming and requested modes and create a pure transition plan.
2. Allocate or adopt a complete display pair whose pitch and height can safely
   represent every mode that will scan it.
3. Register the relevant pair before each blocking video configuration, then
   query the final state before retiring pre-game allocations.

Ordinary transitions allocate the union of incoming and target capacity when
the incoming pair cannot be reused. A frame-packed transition uses the still-
registered adopted pair for the 1280x720 bridge when that pair can represent
both the incoming mode and the bridge. Otherwise, runtime buffers use union
capacity and are registered as 1280x720 before configuring the bridge. Target
registration always precedes target configuration.

Every successful configuration updates the tracked current resolution. Adopted
buffers remain owned until the requested mode is confirmed. A partial failure
can therefore restore the exact incoming mode from that pair when target-only
runtime buffers cannot represent it. Shutdown retains WP-650's bounded safe-
720 fallback when a completed frame-packed session deliberately released a
larger incoming pair.

The transition emits separate plan and result markers. The final focused Cell
probe in RPCS3 0.0.42 records a 720p-to-1080p plan with 7680-byte pitch and
1080-row capacity, completes the transition, renders four 1080p/30 frames with
no missed slots, and restores 720p through the same live buffer pair.

## Consequences

No blocking output-mode switch begins before target-safe storage exists, and no
pre-game display pair is freed while it may still be scanout-visible. The pure
policy matrix covers 480p, 720p, 1080p, and frame-packed paths without requiring
PS3 hardware.

This remains source and emulator evidence. RPCS3 does not advertise the native
frame-packed mode, and the ordinary 720p-to-1080p pass does not identify or fix
the current physical Start Game failure. WP-625 v1.17 remains byte-identical;
the next console evidence is
`/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`.

## Revisit trigger

Decode the exact WP-625 trace first. If it reaches the video transition, add
the WP-655 plan/result markers to a later bounded hardware diagnostic. Only
after ordinary and frame-packed hardware transitions complete should a game
package adopt this source change.
