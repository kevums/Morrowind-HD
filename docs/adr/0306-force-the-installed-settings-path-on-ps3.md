# ADR 0306: Force the installed settings path on PS3

## Status

Accepted for the WP1145 implementation and WP1146 v1.87 hardware gate.

## Context

WP1144 v1.86 still returned to XMB. Physical traces proved that direct C reads of
the installed `defaults.bin`, configuration, resources version, and owner-provided
`Morrowind.esm` all succeeded. However, option parsing selected legacy variant 951
instead of variant 954 because its package sentinel was reported unreadable. The
legacy route used the process current directory and failed at settings loading.

The failure is therefore after valid RSX, video, SDL, and installed-root access.
It is not evidence of an absent package file or a renderer failure.

## Decision

Make variant 1145 the unconditional ordinary PS3 option-parsing route. Do not use
package sentinels to select the runtime-root behavior. Load
`/dev_hdd0/game/OMWP00010/USRDIR/openmw/defaults.bin` through that exact literal on
PS3 and keep the constructed path only as diagnostic evidence.

Write unique variant-1145 parse, defaults, settings-path, logging, and exception
traces. The settings-path trace records active configuration roots, constructed
and literal paths, equality, readability, and byte counts.

## Evidence

`reports/runtime/wp1145-direct-installed-settings-rpcs3-0001` ran the exact
installed-title stage. Variant 1145 completed all 30 option-parsing stages,
`defaults.bin` supplied 483 settings, the direct and constructed paths were equal
and readable at 61,004 bytes, `Morrowind.esm` loaded, renderer handoff and the
engine loop were observed, and no fatal exception was recorded.

This is RPCS3 implementation evidence only. Physical single-player menu and world
visibility remain unproven until WP1146 v1.87 is tested on the PS3.

## Consequences

The ordinary PS3 build no longer depends on hidden sentinel selection for a
required filesystem contract. Historical sentinels remain packaged only for
older diagnostic features. TES3MP is not compiled into this image; base
single-player remains the only hardware gate under test.
