# ADR 0336: Render the PS3 cursor through MyGUI

## Status

Accepted for WP1214, pending physical visibility confirmation.

## Context

OpenMW normally creates SDL color cursors, enables the SDL hardware cursor, and hides the MyGUI pointer. The PSL1GHT SDL video backend does not provide a visible platform cursor plane, so menus and the PS3 display/depth settings remained interactive but had no visible mouse pointer.

The native MyGUI bridge already renders ordinary UI batches through RSX, including alpha-blended atlas textures, and is therefore the supported software path for a PS3 cursor.

## Decision

On PSL1GHT only:

- keep the SDL cursor manager disabled;
- enable MyGUI's pointer after cursor resources are created; and
- update MyGUI pointer visibility from both `setCursorVisible` and `setCursorActive`, using their conjunction.

Desktop and other upstream platforms retain the existing hardware-cursor behavior. Emit a one-time `OPENMW_PS3_SOFTWARE_CURSOR` startup marker so RPCS3 can prove that the intended platform path initialized.

## Consequences

The cursor participates in the same native UI rendering and stereo duplication policy as the HUD and menus. It is hidden during gameplay when OpenMW marks the cursor invisible or inactive, avoiding a permanently overlaid pointer.

RPCS3 can verify initialization and UI submission stability. Final pixel-level visibility and hotspot behavior still require the physical PS3 hardware check requested by the user.
