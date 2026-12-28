# ADR 0133: Trace parse options and batch runtime-path fixes

## Context

WP949 v1.80 returned to XMB on a physical PS3 after Start Game. Unlike the
earlier exits, its durable evidence completes all 31 SDL VIDEO stages, all 10
SDL subsystem stages, and all 15 engine-constructor stages. The engine trace
then reaches `parse_options_begin`, followed by `wrap_return` with value 1.
This is a caught `std::exception` and deliberate application exit, not an SDL
or RSX crash.

RPCS3 completes the same option parser and reaches `Unknown Shipwreck, Cabin`,
so physical evidence is required to identify which filesystem operation
differs. The next hardware session may be brief; iterating one package at a
time would waste the remaining opportunity.

## Decision

Add a durable 30-stage parse-options trace and a durable fatal-exception text
record. Select three cumulative behaviors using package sentinels while
keeping one exact EBOOT:

1. WP951 records the baseline parser stage and exception text.
2. WP952 additionally uses `/app_home` as the explicit runtime base and writes
   its OpenMW log to `/dev_hdd0/tmp/openmw-wp952.log`.
3. WP953 additionally makes creation of the user configuration and screenshot
   directories non-throwing, while retaining error reporting.

Package all three in advance. Each package is a single-player update for
`OMWP00010`, targets `Unknown Shipwreck, Cabin`, contains all four
owner-provided `ICONS` assets, and contains no Bethesda game data.

## Evidence

The exact Cell image linked successfully. Its EBOOT is 18,628,576 bytes with
SHA256
`b6159b8177d00c9c30c5a00d49838f516a01e6fe4961e234d09363dea6c93d07`.

Forced-1080p static-interpreter RPCS3 runs passed for all three configurations:

- `reports/runtime/wp951-owned-goty-parse-options-rpcs3-0001`
- `reports/runtime/wp952-owned-goty-parse-options-rpcs3-0001`
- `reports/runtime/wp953-owned-goty-parse-options-rpcs3-0001`

Each run completed all 30 parse stages without a fatal exception, loaded all
three owner-provided GOTY masters, activated the cabin, submitted 15 world
draws, uploaded at least 340 geometry objects, and passed independent 1280x720
framebuffer readback. RPCS3 is implementation evidence only, not physical-PS3
proof.

All three finalized update PKGs passed exact raw inventory validation: 374
files, 63 directories, 437 items, the correct variant sentinel, and all four
hash-pinned branding assets. No Bethesda content extensions were present.

## Consequences

The hardware operator tests WP951, WP952, and WP953 in order, stopping as soon
as the cabin becomes visible. Package-specific filenames preserve every
iteration's parser/exception result even though later updates share the same
title ID. The separate TES3MP physical start-to-visible-world gate is not
implied by this single-player batch and remains open. CECHA/B remains deferred.

## Physical result

Kevin tested all three packages in order. WP951 v1.81, WP952 v1.82, and WP953
v1.83 each returned to XMB; none displayed the cabin. The captured WP951 parser
trace completed configuration reading and logging, then stopped at stage 13,
`settings_begin`. The valid exception record says that `defaults.bin` was not
found. Each raw package inventory contains the expected 61,004-byte file at
`/USRDIR/openmw/defaults.bin`, so the next investigation is the physical
`/app_home/openmw/defaults.bin` lookup or filesystem metadata check.

No WP952- or WP953-specific trace was captured, so their sentinel-selected
behavior is not claimed as physically confirmed. No TES3MP package was tested.
