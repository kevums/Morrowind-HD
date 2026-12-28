# ADR 0126: Recover physical mono RSX initialization

## Context

WP934 single-player completed its physical pregame path, but Start Game returned
to XMB. The latest durable handoff attempt recorded native device initialization
returning false and then a complete orderly cleanup. It did not reach the
OpenMW engine, content loading, or native-world presentation. WP935 TES3MP was
not tested.

The RSX device initialized two stereo eye targets even for the ordinary mono
720p profile. Each eye owned a 1280x720 color surface and depth surface. The two
unneeded eyes therefore reserved 14,745,600 bytes of the physical console's
local RSX memory. RPCS3 had tolerated this allocation pattern, so its earlier
success did not answer the physical-memory question.

The former durable handoff trace reduced every internal initialization failure
to one top-level false result. A second hardware attempt would not have located
the failing allocation or setup substage.

Separately, the rolling update model cannot remove an older single-player
sentinel merely by omitting it from a later update. Session selection therefore
needed an explicit file rather than relying only on sentinel presence/absence.

## Decision

For mono, initialize the shared color and shadow targets and return before
allocating stereo eye targets. Preserve the existing eye-target allocation and
routing path for every active stereo layout.

Write each native RSX initialization begin/completion boundary to
`/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt`, truncating on a new
initialization attempt and appending contiguous schema-1 records thereafter.
Keep the same records on TTY for RPCS3 analysis.

Select automated sessions from `/app_home/openmw/session-mode.txt` using the
exact values `single-player` and `tes3mp`. Retain the WP894 sentinel only as a
compatibility fallback when no valid explicit selector exists.

## Evidence

The exact rebuilt EBOOT
`f94e77a2c27b1595d86ba5d2a1f3fae5d7e7a224bb98829b021175eca17d48f5`
passed the owned-GOTY RPCS3 gate in
`reports/runtime/wp936-owned-goty-physical-rsx-init-fix-rpcs3-0002` using the
static PPU interpreter. Its 27-record RSX trace completed every mono substage,
all three masters loaded, a new game changed into `Unknown Shipwreck, Cabin`,
and the 1280x720 readback contained nonblack world-region pixels. There were no
fatal or `ENOMEM` lines.

The first LLVM attempt is retained as compile-only evidence. Its ten-minute
bound expired while RPCS3 was still compiling the new PPU image; it never
executed guest code and is neither a runtime pass nor a runtime failure.

## Consequences

The physical single-player start-to-visible-world gate remains open. RPCS3
evidence justifies one targeted physical follow-up but is not physical proof.
The TES3MP gate also remains open and has no WP935 physical result. A successful
single-player test will establish the shared engine/RSX/input/display/content
path; TES3MP must still independently establish its added session/network path.
