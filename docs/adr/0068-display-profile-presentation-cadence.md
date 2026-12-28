# ADR-0068: Pace native presentation from the selected display profile

- Status: accepted for source integration; physical performance pending
- Date: 2026-08-20
- Work package: WP-645

## Context

WP-635 defined 720p/60, 1080p/30, and frame-packed 720p/30 selections, and
WP-640 connected those selections to native video modes and per-eye rendering.
The production RSX device still used `GCM_FLIP_VSYNC` identically for every
profile. A fast 1080p or frame-packed frame could therefore be queued at the
display's full refresh cadence even though the selected gameplay target was 30
presentations or stereo pairs per second.

Repeatedly adding an integer approximation of 16.667 or 33.333 milliseconds
would accumulate timing drift. Sleeping until the exact vblank deadline would
also risk queuing the flip just after that vblank. Conversely, trying to replay
all overdue frames after a slow frame would create bursts and increase input
latency.

WP-625 v1.17 remains the current physical renderer-handoff diagnostic. Cadence
work must not replace or modify that package while its handoff trace is
pending.

## Decision

Derive every presentation deadline from one monotonic microsecond epoch and a
slot number:

`deadline = epoch + floor(slot * 1,000,000 / target_fps)`

This keeps both 30 and 60 Hz schedules free of cumulative rounding drift. Queue
the VSYNC flip up to 1,000 microseconds before its deadline so RSX has time to
reach the target vblank. The first frame is immediate. If rendering is late,
select the current slot, report every fully missed slot, and continue from the
next future slot; never emit catch-up flips.

The display-profile plan supplies the target rate. `RsxRenderDevice::present`
uses `sysGetSystemTime`, applies the pure cadence planner, performs any bounded
`sysUsleep`, and only then calls `gcmSetFlip`. Invalid time or sleep results fail
the presentation instead of silently disabling the selected policy. Production
counters retain plans, waits, sleep time, overrun events, missed slots, clock
resets, and rejected requests. Configuration and shutdown result lines expose
the counters to TTY diagnostics.

A dedicated cache-only Cell probe selects 1920x1080/30 and presents four real
RSX frames through this exact method. RPCS3 0.0.42 rendered and read them back,
observed four cadence plans, two waits totaling 26,648 microseconds, zero
missed slots or errors, and 131,530 microseconds elapsed. The runner recognizes this bounded
probe independently of the older all-in-one RSX probe.

## Consequences

720p is capped by a drift-free 60 Hz plan. Both 1080p and each complete
frame-packed stereo pair are capped by the same 30 Hz plan. OpenMW simulation
continues to use elapsed time; the policy controls presentation scheduling and
does not fabricate extra simulation frames.

The counters distinguish configured cadence from achieved performance. A
passing host policy test and RPCS3 timing probe prove schedule arithmetic and
emulated runtime integration, not that physical hardware renders every frame
before its deadline. Sustained 720p/60, 1080p/30, frame-packed 30-pair output,
and simultaneous Move workloads remain physical performance gates after the
WP-625 renderer handoff is fixed.

## Revisit trigger

After physical gameplay starts, collect cadence results for each profile over
at least 60 seconds. Treat any missed slot as performance evidence, correlate
it with native draw/upload counters, and tune scalable terrain, water, shadow,
and shader settings without weakening the selected presentation contract.
