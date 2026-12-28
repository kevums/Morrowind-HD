# ADR 0088: Stock TES3MP remote-actor attribution to native RSX

## Decision

Require a stock-protocol second client to prove that TES3MP remote-player state
crosses the full OpenMW scene and shared native-render path. The diagnostic peer
must observe the RPCS3 player's actual cell and transform, enter the same cell at
a bounded offset, and remain present long enough for OpenMW to instantiate and
submit its NPC geometry.

The OpenMW remote-player bridge names the placed actor's root OSG state set with
a PS3-private provenance tag. The render-leaf bridge continues to reject all
ordinary dynamic drawables; it admits only dynamic leaves carrying that exact
tag. The tag is retained in the resolved draw and counted independently at the
native resource sink. Scene creation and the first attributed RSX submission
both produce guest marker files and TTY records.

The Windows anchor delays its connection to match the measured static-interpreter
engine startup. This avoids the stock server's 60-second login watchdog while
leaving the server and Cell protocol implementation unchanged. After mirroring
the live cell it remains connected for 15 seconds, then exits cleanly. The
runner requires the anchor, scene marker, render marker, inherited owner-GOTY
world gate, and preservation of the original server PID and executable path.

## Evidence boundary

RPCS3 with the static PPU interpreter accepts the owner-GOTY TES3MP run. The
stock 0.8.1 peer mirrors `Unknown Shipwreck, Cabin`; OpenMW creates one remote
actor; and the provenance tag reaches 21 native RSX draw submissions. The run
also retains the inherited 15-draw owner-world and independently verified
1280x720 framebuffer gates.

This closes only the RPCS3 scene-to-native-submission attribution gap. The
framebuffer capture predates the delayed peer and therefore does not establish
a pixel-isolated view of the remote actor. Remote motion, disconnect removal,
long-duration multiplayer, latency behavior, and physical scanout remain open.

RPCS3 is implementation evidence, never physical proof. Kevin has never seen
in-game geometry on physical PS3. No WP-896 package exists and no hardware test
is requested. WP-891 v1.71 remains the frozen physical target with a pending
result. Single-player and TES3MP physical start-to-visible-world gates remain
separately open. CECHA/B work remains deferred.
