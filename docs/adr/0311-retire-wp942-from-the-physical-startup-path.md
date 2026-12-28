# ADR 0311: Retire wp942 from the physical startup path

## Status

Accepted for the WP1155 implementation and WP1156 v1.92 hardware gate.

## Context

The WP1154 v1.91 physical run again returned to XMB. Its runtime-root trace was
current (`schema=5 build=1153`) and proved that the image launched, read every
required installed file, and successfully wrote the root header. No engine-stage
record was appended to that file. The supplied wp942 engine trace remained
byte-identical to WP1148.

Immediately after the native handoff returns, WP1153 attempted to open wp942 with
`wb` before it attempted to append the same record to the proven runtime-root
file. Therefore the hardware evidence places the exit at or within that first
wp942 operation; the root append was never reached.

## Decision

Remove the wp942 path from the compiled image and route all early engine,
option-parsing, settings, and caught-exception records exclusively to:

`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

The runtime-root header truncates the file once during startup. Every later record
opens the same file in append mode, writes directly with `std::fprintf`, flushes,
and closes it.

## Consequences

WP1155 cannot access wp942 because the filename is absent from the final Cell
image. Its installed-layout RPCS3 gate confirmed that wp942 remained absent while
the runtime-root file received the full engine/parse/settings sequence and the
engine loop remained alive.

RPCS3 is implementation evidence only. WP1156 v1.92 remains a physical test, and
single-player title-menu or world visibility is not claimed until hardware shows
it. TES3MP remains excluded.
