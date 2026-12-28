# ADR 0054: consume the native profile in OpenMW gameplay input

## Status

Accepted for WP-500.

## Context

WP-495 placed the native pre-game transaction before OpenMW startup and
published its selected profile through an immutable process binding. The
production `MWInput::InputManager` did not consume that binding. Move poses,
buttons, locomotion, and pointing therefore stopped at the platform-neutral
router even though the complete game shell contained the pre-game selector.

Move tracking is camera-relative. Publishing a Move profile without a known
player reference would make hand placement and pointing depend on camera
placement, while silently falling back to DS3 would violate the selected
profile. OpenMW action values also use the range `[0, 1]`, with centered axes
at `0.5`, rather than the router's signed axes.

## Decision

- Require a Move confirmation pose before saving a Move profile: hold the
  primary Move at the configured shoulder and point it forward. Derive an
  inverse-orientation/player-origin calibration from that pose. DS3 requires
  no calibration. Keep the saved `INPUTCFG` record exactly 16 bytes and
  recapture calibration each boot.
- Publish the configuration and calibration together. Reject a Move
  publication without a valid calibration and never substitute DS3 after a
  Move selection.
- Start a production `Ps3OpenMwInputRuntime` from
  `MWInput::InputManager`. DS3 retains OpenMW's ordinary SDL controller path.
  A Move profile restarts Eye/GEM tracking, transforms each camera-space
  sample into player space, derives pointing axes, and routes it through the
  shared motion intent and OpenMW action adapters.
- Map menu, activate, use, jump, sneak, movement, and smooth-look intent to
  OpenMW action channels. Native Move channels are authoritative; neutralize
  them on tracking, transform, or routing failure. A temporary no-frame result
  preserves the last sample. Apply snap turns directly to player yaw when
  looking is enabled and no GUI is active.
- Fail OpenMW input construction if the immutable binding, native runtime, or
  startup marker cannot initialize. Emit a startup marker and first-sample or
  first-failure telemetry for later hardware certification.
- Keep motion attack classification, blocking, tracked-hand rendering, and
  ArcDash collision resolution as explicit sideband outputs. WP-500 does not
  claim their downstream mechanics/rendering/physics integrations.

## Consequences

OpenMW's normal action readers, including mechanics and Lua input consumers,
now receive authoritative Move values through `BindingsManager`, while the
gamepad-first DS3 path remains unchanged. Loss of Move tracking fails closed
to neutral values instead of changing profiles or leaving movement latched.

Host tests execute the action mapping, edge/held behavior, calibration math,
publication gate, and failure policy. The full GCC 13.2 PPU OpenMW target
compiles and links the production `MWInput` consumer. The shared packaged
pre-game probe executes under RPCS3. RPCS3's complete SELF still stops at its
known `_sysProcessElf` pre-main loader limitation, so the production startup
marker and physical Move behavior are not observed there.

Physical PS3 certification remains necessary for Move reference capture,
camera tracking, downstream hand/combat/ArcDash integration, and simultaneous
Move plus 720p frame-packed performance.
