# ADR 0338: Render the PS3 cursor as the final fixed-UI packet

## Status

Accepted for WP1216 hardware testing.

## Context

WP1214 disabled SDL's unsupported PSL1GHT hardware cursor and made the MyGUI pointer widget visible. RPCS3 window inspection appeared to show an arrow, but physical PS3 testing showed no software cursor. The initialization marker only proved that visibility was requested; it did not prove that pointer geometry entered the custom native MyGUI-to-RSX batch stream.

The PS3 renderer already routes `UiTextured` packets as zero-disparity fixed UI and, in stereo, defers them until both world eyes are complete. That is the authoritative route for a cursor that must appear in menus in mono and both stereo eyes.

## Decision

Keep the MyGUI pointer widget hidden on PSL1GHT and publish the window manager's logical `visible && active` state separately. After the ordinary MyGUI batches, submit an explicit cursor packet through `OsgMyGuiBridge`:

- generate one high-contrast 16x24 ARGB arrow texture;
- generate a six-vertex clip-space quad from MyGUI's current pointer coordinates;
- reuse the geometry while the pointer is stationary and replace only the tiny geometry allocation after movement;
- classify both resources as `FixedUi` and reserve one additional backend geometry and texture slot without reducing world residency;
- mark the packet as a software cursor and emit telemetry only after `rsxDrawVertexArray` is issued;
- report mono and stereo-MRT command emission independently.

## Consequences

Cursor pixels no longer depend on whether MyGUI's internal pointer widget participates in the PS3 batch traversal. The cursor is submitted last, so it cannot be covered by another menu batch, and the existing stereo fixed-UI router duplicates it at zero disparity. Pointer style changes currently retain the explicit arrow instead of selecting MyGUI's contextual resize or drag artwork; restoring those styles is lower priority than hardware-visible menu navigation.

RPCS3 command emission is stronger evidence than the WP1214 initialization marker, but physical PS3 visibility remains the acceptance boundary.
