# ADR 0314: Restore the pre-WP962 RSX boot profile

## Context

WP1160 v1.94 returned to XMB on physical PS3. Its surviving build-1159 gate
snapshot is decisive: `Ps3CpuDisplay::initialize()` returned
`DisplayFailure`, no display frame was presented, and no RSX context reached
the game renderer. OpenMW engine, menu, save, and world loading were not
entered.

WP962 had reduced the shared RSX command/host regions from 1 MiB/2 MiB to
512 KiB/1 MiB for emulator-side exterior memory work. RPCS3 accepted that
reduction, but it had no physical-console validation. The SDOJ presenter that
works on hardware uses a still larger 1 MiB/32 MiB `memalign` profile. The
OpenMW profile immediately before WP962 is the narrower relevant rollback.

## Decision

Restore the shared OpenMW RSX command/host sizes to 1 MiB/2 MiB while keeping
the explicit 1 MiB-page-backed system allocation introduced for OpenMW's
memory budget. Both the pregame display and native renderer use these same
constants and the same single process-lifetime context.

Extend the overwrite-only gate snapshot with the exact display stage, native
result, command bytes, and host bytes. These fields use the one file already
proven to survive the physical XMB return.

Do not copy SDOJ's 32 MiB reservation, portrait composition, assets, or game
specific renderer. Do not resume TES3MP work; this iteration remains the base
single-player path.

## Evidence

The first RPCS3 image rebuilt the pregame translation units but accidentally
linked the older WP932 RSX archive. Pregame initialization and its first frame
passed, then context adoption refused the intentional size mismatch. This is
retained as a rejected build-system control in
`reports/runtime/wp1161-physical-rsx-boot-rpcs3-0001`.

After rebuilding the exact RSX archive, the accepted static-interpreter run in
`reports/runtime/wp1161-physical-rsx-boot-rpcs3-0002` records the 1 MiB/2 MiB
profile, ready display, first frame, context adoption, renderer handoff,
OpenMW engine entry, `Morrowind.esm` load, a surviving engine loop, zero fatal
lines, and zero `ENOMEM` lines. This is implementation evidence, not physical
proof.

## Consequences

WP1162 v1.95 is the next physical single-player test. If it still exits, its
root trace now identifies the exact native display stage and result without
requiring the old stale trace collection. Authentic main-menu visibility,
Load to the shipwreck cabin, and correct broader world scenery remain open
physical gates.
