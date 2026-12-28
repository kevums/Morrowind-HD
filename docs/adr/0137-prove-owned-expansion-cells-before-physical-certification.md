# ADR 0137: Prove owned expansion cells before physical certification

## Status

Accepted on 2026-08-23 for WP-958.

## Context

The product audit only proved that Morrowind, Tribunal, and Bloodmoon loaded
together before the shared engine reached `Unknown Shipwreck, Cabin` in RPCS3.
That does not establish that either expansion can activate and render its own
world data. This gap is independently testable without another physical
package while WP-955's single-player hardware result remains pending.

## Decision

Use the exact WP-957 EBOOT for two owner-linked single-player stages. Parse the
owned ESM record stream directly and require each configured target to occur as
one interior `CELL` record in its corresponding expansion master. Require the
runner to match the exact `Loading cell` line, the relevant loaded-master
marker, a live engine after the post-session grace period, native world
presentation, and an independently verified nonblack 1280x720 framebuffer.

The initial Tribunal candidate, `Mournhold, Royal Palace: Reception Area`,
activated but failed with `std::bad_alloc` while rendering a placed object. It
contains 163 references. Retain that rejected run as capacity evidence and use
lighter expansion-native targets for the paired functional gate:

| Expansion | Cell | References | Representative expansion geometry |
| --- | --- | ---: | --- |
| Tribunal | `Mournhold Temple` | 5 | `In_MH_temple_01` |
| Bloodmoon | `Raven Rock, Mine Entrance` | 14 | `BM_colony_mineentrance01` |

Owner content remains junction-linked and absent from payload manifests. No
WP-958 package is distributable or intended for physical hardware.

## Consequences

Both expansion cells now have start-to-visible-world implementation evidence
on the same exact shared engine image. `REQ-CONTENT-GOTY` remains partial:
physical expansion play, ordinary quest travel, save compatibility, and the
heavy-cell memory envelope are still open.

RPCS3 does not prove physical PS3 behavior. WP-955 remains the only requested
hardware package. The independent physical single-player and TES3MP gates are
unchanged; TES3MP still adds only its session/network layer over the shared
engine, RSX, input, display, and content implementation. This decision adds no
CECHA/B work.
