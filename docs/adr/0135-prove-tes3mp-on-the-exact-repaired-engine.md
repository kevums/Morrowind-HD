# ADR 0135: Prove TES3MP on the exact repaired engine image

## Status

Accepted on 2026-08-23 for WP-956.

## Context

WP-954 repaired the shared OpenMW settings boundary by admitting the required
`defaults.bin` through the native PSL1GHT file probe. Its exact image completed
the single-player cabin and framebuffer gates in RPCS3. The physical
single-player result remains pending WP-955, and no current result exists for
the additional TES3MP session/network layer.

Building a separate multiplayer engine would weaken the evidence because a
successful result could come from an implementation that no longer matches the
single-player hardware candidate. RPCS3 can answer whether the already-repaired
engine selects TES3MP, completes a stock handshake, initializes the same 483
settings, loads the owner GOTY masters, and presents the cabin before any
multiplayer hardware package is justified.

## Decision

Create a WP-956 RPCS3-only stage from the accepted WP-954 manifest. Preserve
the exact EBOOT, OpenMW configuration, renderer, input, display, and content
links. Make only these payload changes:

1. replace `USRDIR/openmw/session-mode.txt` with `tes3mp`;
2. remove the legacy `wp894-single-player.enabled` selector.

Run it against the stock TES3MP 0.8.1 server and require all of the following:

- schema-3 pregame automation explicitly selects TES3MP;
- the stock configuration and request/response session reaches ready;
- the WP-954 defaults trace completes 11 stages, reads 61,004 bytes, and
  initializes 483 settings;
- the WP-954 parse trace completes all 30 stages without a fatal exception;
- all three owner GOTY masters load and the cabin activates;
- native presentation and an independently verified 1280x720 readback pass.

## Consequences

The TES3MP emulator gate now exercises the same repaired engine image as the
single-player candidate, with TES3MP isolated as the additional session/network
layer. This does not prove either mode on physical PS3. WP-955 remains the only
requested physical package, no WP-956 hardware package is created, and a future
TES3MP physical handoff remains a separate gate after the single-player result.

The ordinary PS3 path remains the priority; this decision adds no CECHA/B work.
