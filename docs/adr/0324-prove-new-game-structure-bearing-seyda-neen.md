# ADR 0324: Prove a structure-bearing Seyda Neen view from New Game

## Status

Accepted for the RPCS3 implementation boundary. Ordinary user chargen completion, correct sky or distant background, physical New Game, and stable physical single-player remain open.

## Context

WP1178 proved that the current single-player image can roam between exterior cells and retain terrain, rocks, water, and foliage, but its captures did not contain a building. The user's specific blank-beyond-the-bridge concern therefore remained open. New Game was also a separate explicit gate because the physical WP1166 baseline could load a save to the ship but did not complete New Game.

## Decision

Rebuild the current single-player Cell image with two bounded controller-route repairs. First, add an ordinary-controller departure waypoint that clears the ship collision boundary before resuming the dock-guard follow. Second, use a coarse `10000` right-stick magnitude and a fine `7200` magnitude so the camera can converge without oscillating or falling below the effective dead zone. Do not write the player position, teleport, or invoke the engine console.

Select New Game from the authentic OpenMW title menu using only host D-pad Up and Cross. Require the ordered controller path through the Imperial Prison Ship, hatch, dock departure, race acceptance, and Seyda Neen viewpoint. Arm the existing WP961 native-frame readback and accept only a varied 1280x720 direct framebuffer with at least 92 exterior residents and no fatal or native UI rejection.

The accepted RPCS3 transcript is `reports/runtime/wp1179-native-menu-new-game-panorama-rpcs3-0008`. It records 126 exterior residents, 690,369 nonblack world-region pixels, successful depth variation, and a captured frame at `(-9284.826172, -72899.6875, 92.262573)`. Visual inspection shows multiple attributable stone, plaster, and timber buildings, a central arched doorway, dock structures, ground, rocks, and an NPC. That closes the narrow claim that the world beyond the bridge is wholly blank.

The same frame retains pale blue and white distant sky or background regions. It therefore does not prove correct exterior rendering, broad-world completeness, ordinary chargen completion, or stable gameplay. The generic runner ended incomplete only because RPCS3 was deliberately stopped after the accepted capture; the WP1179 wrapper passed its independent ordered-route, no-shortcut, readback, residency, and zero-fatal gates.

## Consequences

The next independently testable gap is the pale or blank sky/background in this exact accepted viewpoint. Reuse the route and position to inspect sky and atmosphere submissions before changing world placement. RPCS3 remains implementation evidence only; no WP1179 hardware package or test request is created, and TES3MP remains parked behind single-player work.
