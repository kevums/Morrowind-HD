# WP-340 pre-game input profile selection

Status: `portable_pregame_controller_complete_frontend_savedata_adapter_pending`;
evidence level: `host_tested_and_ps3_compile_linked`.

## Outcome

The title now has a portable, gamepad-first pre-game selection controller.
First boot and every invalid-settings recovery path select DualShock 3. A valid
explicit saved choice can restore Move + Navigation or Dual Move, but never
auto-starts the game.

The view model exposes only profile-appropriate fields and shares the exact
device gate used by gameplay routing. Start remains blocked until the selected
DS3 or Eye/Move/Nav combination is connected and required Moves are calibrated.
Profile and hand-map edits signal a tracking-preview restart. Confirm returns
the canonical profile bindings as one immutable `InputConfiguration`; further
edits are locked until an explicit stop/reset.

The `OMPI` schema-1 record persists only profile, dominant hand, single tracked
hand, and Move look mode. It is a fixed 16-byte little-endian record protected
by CRC-32. Invalid magic, version, size, checksum, or enum values all recover to
the DS3 editing default.

## Verification

Release and ASan/UBSan suites pass 13/13. Tests cover profile ordering and
visibility, every readiness/calibration state, invalid frames, hand/look edits,
restart signals, immutable commit, canonical bindings, codec round trips, and
every record rejection class. Both native PPU targets compile and link with
pinned PS3 GCC 13.2.0 under warnings-as-errors. Linked section totals are
1,653,779 bytes for the general probe and 562,299 bytes for the Move probe.

The user-nominated Tumble behavior reference is recorded as black-box-only.
Portable coverage now explicitly proves that tracked hand depth is not
flattened and that a 180-degree inverted quaternion reaches presentation
unchanged. No Tumble code or assets are used.

## Evidence boundary

This package completes the portable menu/readiness/persistence contract, not a
rendered OpenMW/MyGUI screen. The PS3 UI-event adapter, transactional savedata
binding, live pre-game tracking preview, and native gameplay handoff remain.
Consequently WP-340 does not yet warrant a hardware package.
