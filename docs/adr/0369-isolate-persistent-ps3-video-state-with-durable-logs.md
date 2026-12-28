# ADR 0369: Isolate persistent PS3 video state with durable logs

## Status

Accepted for WP1287 hardware isolation.

## Context

WP1286 reproduced the black-screen console freeze with the exact WP1214
executable. The original WP1214 package had previously reached observable UI.
Its payload differs from WP1286 only in `PARAM.SFO` and the later retained
1080p side-by-side request sentinel. Update PKGs cannot remove files already
installed by earlier rolling updates, and the valid pre-game saved record can
also retain a display profile independently of those sentinels.

The next hardware test also needs durable evidence. Reusing old trace filenames
would make a missing or early trace ambiguous because an older file could still
be present under `/dev_hdd0/tmp`.

## Decision

Build WP1287 from the recorded WP1214 raw ELF. Make equal-length substitutions
only in constant data:

- redirect `OPENMWPS3-INPUT` to the fresh `OPENMWPS3-W1287` savedata slot;
- redirect both installed stereo-sentinel paths to nonexistent WP1287 names;
- redirect the boot, handoff, RSX, video-transition, and video-confirmation
  traces to WP1287-specific filenames.

The ELF `.text` section remains byte-identical to WP1214. The fresh savedata
slot plus ignored legacy sentinels makes the initial selection the default
720p/60 mono profile. Existing savedata and installed sentinels are preserved.

## Consequences

If WP1287 boots, persistent display state caused the current failure. If it
freezes, the set of newly created WP1287 log files identifies the last durable
checkpoint without relying on stale traces. This package is an isolation build,
not a cursor, stereo, performance, or rolling-baseline acceptance build.
