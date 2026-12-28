# ADR 0308: Mirror early failures into the surviving engine trace

## Status

Accepted for the WP1149 implementation and WP1150 v1.89 hardware gate.

## Context

WP1148 v1.88 still returned to XMB. Physical traces prove that the intended
build ran, all installed files were readable, RSX and SDL initialized, and the
engine constructor completed. The engine trace then recorded option parsing
beginning, omitted option parsing completion, and recorded wrapper return code
one. This identifies a caught standard exception at the option-parsing boundary.

The owner supplied every OpenMW text file present after the run. Trace filenames
that had been deleted before launch were absent even though the handoff trace
reported a successful entry-marker write. Files that already survived on disk,
especially `openmw_ps3_wp942_engine_trace.txt`, were updated successfully.

## Decision

Use `openmw_ps3_wp942_engine_trace.txt` as the single durable early-failure
channel. Write engine, option-parsing, settings, and exception records through
the PSL1GHT LV2 filesystem calls. After every record, call `sysLv2FsFsync` before
closing the descriptor. Truncate the existing file at the first engine stage and
append thereafter.

Do not create dedicated parse, settings, or exception files for variant 1149.
Sanitize and capture up to 512 exception-message bytes in a fixed stack buffer so
the exception path performs no dynamic allocation.

## Consequences

The next physical result needs only the surviving engine trace to identify the
exact parse stage and caught exception. Existing broader RSX and SDL traces remain
useful but are not required to preserve the failure message.

RPCS3 can validate the trace contract but cannot prove physical persistence or
single-player visibility. TES3MP remains excluded while base single-player is the
active hardware gate.
