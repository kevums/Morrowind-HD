# ADR 0319: Make the PS3 low-memory splash a valid TGA stream

## Status

Accepted for the emulator-tested source line. Physical confirmation remains open.

## Context

WP1166 v1.97 displayed an exact-magenta field behind a correctly colored
`Loading Interior` widget on physical PS3. Its OpenMW log reported failures for
both selected splash files. OpenMW creates its missing-image warning texture as
pure RGB `(255, 0, 255)`, matching the captured field.

The PS3 stage intentionally overrides the owner's 1024x1024, roughly 3 MiB TGA
splashes with a copyright-safe 1x1 neutral image. That generated image was only
21 bytes: an 18-byte header and one 24-bit pixel. OSG 3.6.5's TGA reader always
seeks 26 bytes back from the end to inspect a TGA 2.0 footer. The 21-byte stream
therefore fails before decoding and OpenMW substitutes its magenta warning
image.

The owner clarified the physical route boundary: New Game did not complete;
Load Game was the route that reached the ship and accepted input before the
native UI status-9 crash. Neither route has confirmed correctly rendered,
stable physical gameplay.

## Decision

Append the standard 26-byte TGA 2.0 footer to every generated low-memory splash.
Keep the image 1x1, 24-bit uncompressed BGR, neutral RGB `(16, 16, 16)`, and do
not package derived Bethesda splash artwork.

Make the OSG plugin contract decode this exact 47-byte fixture in addition to
its ordinary TGA round trip. Stage and manifest validation require all 11
overrides to have the exact format and identity.

## Evidence

The focused Python tests pass 10/10 and all 31 compiled host tests pass. The
real host OSG plugin contract decodes the fixture, and the PPU OSG plugin probe
links successfully.

RPCS3 static interpretation in
`reports/runtime/wp1169-valid-lowmem-splash-rpcs3-0002` starts canonical New
Game, loads `Imperial Prison Ship`, reaches the native-world-active marker, and
remains alive for the 300-second post-session grace. It reports no splash decode
errors, no magenta clear probe, and no fatal lines.

This is emulator evidence only. WP1166 remains the frozen physical benchmark;
no WP1169 hardware package was created or requested. Physical New Game, the
WP1168 status-9 repair, correct world rendering, and stable single-player
gameplay remain open gates. TES3MP remains parked.
