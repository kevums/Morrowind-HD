# ADR 0316: Make the installed config the sole content owner

## Context

WP1164 v1.96 returned to XMB on physical PS3. The complete current log set
shows that RSX initialization, the SDL video path, the OpenMW engine
constructor, settings loading, and option parsing all ran. OpenMW then
reported `Content file specified more than once: Morrowind.esm` and quit
peacefully.

The installed title contained two configuration files. The authoritative
installation file at `USRDIR/openmw/openmw.cfg` declares the owner-provided
data path, `Morrowind.bsa`, and `Morrowind.esm`. A persistent user file at
`USRDIR/config/openmw/openmw.cfg`, left by an earlier iteration, also declared
`Morrowind.esm`. An update package does not remove a file merely because a
newer payload omits it.

## Decision

Package a managed one-byte user configuration containing only a line feed at
`USRDIR/config/openmw/openmw.cfg`. This overwrites the stale persistent file
while preserving OpenMW's normal two-level configuration search:

- the installation configuration remains the sole content owner;
- the user configuration remains a valid writable override location;
- no Bethesda game data is added to the package;
- the WP1163 executable and restored physical RSX profile remain unchanged.

## Evidence

The physical WP1164 capture is archived at
`reports/runtime/wp1164-v1.96-hardware-xmb-0001`. The OpenMW log names both
configuration files and the duplicate-content error explicitly. The durable
root trace reaches engine schema 9 sequence 9 before option parsing returns
false, so this is not evidence of an RSX or SDL failure.

WP1165 reproduces the exact two-config layout in RPCS3 with the managed user
file and must load `Morrowind.esm`, enter the engine loop, and produce no
duplicate-content or fatal line. RPCS3 remains implementation evidence only.

## Consequences

WP1166 v1.97 is the next physical single-player test. The main-menu and
shipwreck-cabin hardware gates remain open until observed. TES3MP remains
parked.

WP1166 subsequently passed the physical configuration boundary: the native
OpenMW menu and title audio appeared, and both New Game and Load advanced into
engine content paths. ADR 0317 freezes that exact package as the physical
baseline while recording the later magenta-rendering and MyGUI status-9
failures.
