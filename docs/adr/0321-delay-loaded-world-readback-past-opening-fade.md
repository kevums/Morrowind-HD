# ADR 0321: Delay loaded-world readback past the opening fade

## Status

Accepted for the RPCS3 implementation boundary. Physical PS3 rendering remains open.

## Context

WP1175's first direct framebuffer readback showed a black world region while the HUD and focused hatch prompt were visible. Earlier current-renderer evidence had shown a populated cabin and exterior, so treating that first frame as a renderer regression would have contradicted the known opening-fade behavior isolated by WP1052.

## Decision

Reuse the exact WP1175 EBOOT and enable the existing release-disabled WP1052 readback delay. Select Load and `Autosave.omwsave` through the authentic menu with controller input, arm on the first native-world submission, and capture 120 presentations later.

Accept the cabin pixel gate because the delayed 1280x720 readback contains 860,054 nonblack pixels, including 642,141 in the world region, and visibly contains textured wooden cabin surfaces, lighting, HUD, and the hatch prompt. The first-frame WP1175 PPM is therefore classified as the opening fade, not persistent renderer failure.

The same ordinary controller A route then unloads `Unknown Shipwreck, Cabin`, loads `Azura's Coast Region (16, 4)`, and fills the eight-cell neighbor grid without a fatal. Because the retained readback had already been released, this transition is not used to claim correct exterior pixels.

## Consequences

Current-image authentic Load to a correct cabin is closed in RPCS3. The next emulator gate is a delayed direct readback after the ordinary hatch transition. No renderer repair, hardware package, hardware request, New Game claim, physical stability claim, or TES3MP claim follows from WP1176.
