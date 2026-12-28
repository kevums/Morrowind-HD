# ADR 0310: Remove buffer formatting from the physical engine-trace boundary

## Status

Accepted for the WP1153 implementation and WP1154 v1.91 hardware gate.

## Context

The WP1152 v1.90 physical run showed a black screen followed by return to XMB.
Its installed-runtime-root trace was current (`schema=4 build=1151`), proving that
the installed image launched and read the required runtime files. The supplied
engine trace was byte-identical to the earlier WP1148 trace and therefore stale.
No WP1151 record was appended to either preexisting destination.

The first post-handoff record was attempted immediately after `GameShell::begin()`
returned. Both the WP1149 raw-LV2 implementation and WP1151 stdio implementation
constructed that record with `std::snprintf` before opening either destination.
In contrast, the physically current runtime-root header and the older physical
engine trace were produced by direct `std::fprintf` calls.

## Decision

Write every early engine, option-parsing, settings, and caught-exception record
directly to each destination with `std::fopen`, `std::fprintf`, `std::fflush`, and
`std::fclose`. Do not construct an intermediate trace line with `std::snprintf`.

Continue mirroring records to both preexisting physical paths:

- `/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

The first engine record truncates the engine trace, while the runtime-root header
truncates its own file before engine records are appended. This makes current-build
identity unambiguous in either surviving copy.

## Consequences

The WP1153 installed-layout RPCS3 run replaced both preexisting files and carried
the complete engine/parse/settings sequence without a caught exception. This is
implementation evidence only; it does not establish physical PS3 success.

WP1154 v1.91 is the next physical gate. If it still returns to XMB, the last record
in either file identifies the next boundary without requiring additional trace
filenames. TES3MP remains excluded so this gate tests the base single-player image.
