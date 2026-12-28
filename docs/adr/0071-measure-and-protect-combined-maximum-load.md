# ADR-0071: Measure and protect the combined maximum-load configuration

- Status: accepted for source integration; physical maximum-load run pending
- Date: 2026-08-20
- Work package: WP-665

## Context

The product requirement is not merely separate support for Move, stereo, and
30 Hz. A regular PS3 must sustain two camera-tracked Move hands simultaneously
with 720p frame-packed output at an absolute floor of 30 stereo pairs per
second. Existing Move, stereo-routing, and cadence counters could each pass
without proving that exact joined configuration. They also provided no bounded
rule for sacrificing optional effects before gameplay inputs or stereo output.

Physical renderer handoff is still pending the WP-660 dual-channel trace. That
blocks a real maximum-load run, but it does not block defining, compiling, and
emulator-checking the joined measurement path.

## Decision

Configure one process-wide performance runtime from the saved pre-game input
and display profiles. Only Dual Move, two expected hands, frame-packed output,
and 30 target pairs per second is the required maximum-load configuration.

Join each presented pair to the latest unconsumed input observation and record:

- Move update duration and readiness;
- actual visible, non-lost tracked-hand count;
- frame-work duration;
- present-to-present stereo-pair interval; and
- the delta of cumulative cadence-missed slots.

A complete maximum-load pair passes at no more than 33,334 microseconds, with a
fresh ready two-hand sample, frame work within the same budget, input work at
no more than 8,000 microseconds, and no cadence miss. The first pair and the
first pair after durable checkpoint I/O are incomplete rather than failures.

After three consecutive complete misses, reduce one optional-effects tier.
After 120 consecutive passes, recover one tier. All tiers preserve Move
tracking, tracked-hand presentation, both stereo eyes, and fixed UI. The
quality directives are:

- full: three shadow cascades, 100-percent distant terrain, filter allowed;
- protect gameplay: two cascades, 75-percent terrain, filter disabled; and
- minimum effects: one cascade, 50-percent terrain, filter disabled.

The current production consumer enforces filter suppression. Shadow and
terrain remain directives until their renderer/scene consumers are connected;
their presence in a trace is not evidence that those reductions occurred.

Append cumulative schema-1 records to
`/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt` every 120 required measured
pairs, at each tier change, and at shutdown. Accept physical maximum-load
performance only after 18,000 measured pairs with no floor miss, cadence miss,
quality transition, or preservation failure and with the full tier retained.

## Consequences

The runtime can no longer infer maximum-load success from disconnected
subsystem counters, and optional scanline/CRT work is automatically shed before
required interaction, stereo, or UI paths. The strict analyzer distinguishes a
short clean observation from a ten-minute physical acceptance run.

The focused RPCS3 probe validates the real Cell production timing hooks and
1080p/30 cadence in a non-maximum configuration. It does not emulate Move
camera tracking or certify frame-packed HDMI. No WP-665 hardware package
supersedes WP-660 while renderer handoff remains unresolved.

## Revisit trigger

Decode the WP-660 WP530 fallback trace and repair the physical handoff. Then
connect the shadow and terrain directive consumers, build a bounded game
update, and run the ten-minute dual-Move/frame-packed hardware acceptance trace.
