# ADR 0128: Trust a successful native video transition

## Context

WP939 single-player returned to XMB on physical PS3 after Start Game. Unlike
WP937, its native 1080p-to-720p `videoConfigure()` call succeeded and both
display buffers registered successfully. The only failing operation was a
follow-up confirmation that required `videoGetResolution()` and
`videoGetState()` to report the requested mode immediately.

PSL1GHT defines the last `videoConfigure()` argument as the blocking flag, and
its ordinary samples proceed after a zero return without imposing this extra
state-equality gate. The physical result therefore localized an overly strict
application invariant rather than another failed native transition.

## Decision

After successful native configuration and display-buffer registration, treat
the transition as complete. Query resolution dimensions and current video
state for diagnostics, but do not unwind a successful transition solely
because either query fails or reports a transient mismatch.

Write the query results and acceptance decision to
`/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt`. Preserve the
ordered WP938 transition trace, recording the two queries as advisory phases.

## Evidence

The byte-exact WP939 physical capture is archived at
`reports/runtime/wp939-hardware-xmb-0001`. Its WP938 trace contains successful
`target_configure` and `target_buffers` records followed by the failed
`target_confirm` record. Its latest WP625 handoff attempt failed before RSX
sink or frame binding; older ready files in the capture are stale survivors.

The exact repaired EBOOT
`f86f93753a50e4c86bad57772614d85c3ae38545928d0b1408f66858c63d592b`
passed a forced-1080p static-interpreter RPCS3 run at
`reports/runtime/wp940-owned-goty-nonfatal-video-confirmation-rpcs3-0002`.
The run executed the changed-mode configure-then-register path, accepted its
confirmation, loaded all three owned GOTY masters, activated `Unknown
Shipwreck, Cabin`, and passed native world presentation and readback with no
fatal or `ENOMEM` lines.

## Consequences

RPCS3 validates the implementation path but is not physical proof. One new
single-player package is justified. The physical single-player
start-to-visible-world gate remains open. WP935 TES3MP remains physically
untested and is not reissued until the shared display path succeeds on
hardware. CECHA/B remains deferred.
