# ADR 0055: bridge native Move hands and combat into OpenMW

## Status

Accepted for WP-505.

## Context

WP-500 made Move locomotion, look, buttons, and use input visible through
OpenMW's ordinary action readers. Its remaining hand-presentation, classified
attack, charge, block, and ArcDash values were sidebands with no production
consumer. That preserved a clear evidence boundary, but a selected Move
profile still could not drive first-person hands or ordinary combat mechanics.

Hand poses are calibrated in player space, while OpenMW uses X-right,
Y-forward, Z-up scene units. OpenMW's animation traversal also rewrites the
first-person arm skeleton every frame. Combat must continue through the
existing animation, hit, skill, resistance, and damage paths rather than
creating a parallel motion-only damage model.

## Decision

- Publish the complete `OpenMwActionFrame` as one main-thread sideband with its
  configuration generation and a monotonic sequence. Reject an unpublished
  generation and replace the whole frame on every sample so tracking or route
  failure cannot leave stale hand, attack, or block state.
- Preserve tracked-hand presentation while gameplay controls are disabled, but
  clear attack, block, and ArcDash intent. Clear the sideband before native
  input startup and during teardown.
- Convert a visible optical or predicted player-space hand from metres to
  OpenMW units using `69.99125109` units per metre and map `(x, y, z)` to
  `(x, -z, y)`. Apply handed Morrowind mesh-alignment rotations and a mirrored
  15-unit model anchor. Reject fixed, invisible, invalid, or untracked poses.
- After OSG update traversal and before rendering, override only the player's
  first-person left and right forearm transforms. Disable culling on that
  object once, refresh skeleton bone matrices, and leave ordinary animation in
  control whenever the selected profile is DS3 or the sideband is not current.
- For a current motion-driven player attack, translate Chop, Slash, and Thrust
  into OpenMW's existing attack type, and return the classified charge from
  `CharacterController::calculateWindUp`. This selects normal attack
  animations and continues through OpenMW's existing hit and damage path.
- For Move profiles, require the current `blockHeld` sideband in addition to
  OpenMW's ordinary `isReadyToBlock` result. DS3 retains ordinary automatic
  blocking behavior.
- Leave ArcDash collision and navigation resolution for a separate package.
  It requires an explicit Bullet/Detour world adapter and is not part of
  WP-505.

## Consequences

The complete GCC 13.2 PPU OpenMW target now links coherent native Move
sidebands to first-person presentation and ordinary combat selection. Portable
host tests execute publication/clear behavior, generation and sequence
handling, attack/charge preservation, coordinate conversion, mesh alignment,
and fixed-hand rejection. The linked binary contains the production hand,
sideband, animation, and mechanics consumers.

The exact v0.70 packaged SELF is accepted by RPCS3 and reaches the repeatable
`_sysProcessElf` limitation before OpenMW `main`, with no fatal line and no
configuration change. Therefore RPCS3 does not observe the tracked-hand
telemetry or execute the production mechanics path. Physical PS3 validation
remains required for hand alignment, motion combat feel, simultaneous Move and
frame-packed performance, and all ArcDash behavior.
