# ADR 0028: Pre-game input profile selection

- Status: accepted
- Date: 2026-08-14
- Work package: WP-340

## Context

The game must start gamepad-first while exposing explicit pre-game choices for
DualShock 3, one Move plus Navigation Controller, and two Move controllers.
Those choices change locomotion, hand presentation, and device requirements.
They cannot be inferred after loading gameplay, silently switched when a
device disappears, or represented by a second set of gameplay bindings.

Move profiles also need a pre-game place to expose Eye/controller connection
and calibration state. A corrupt or newer settings record must never strand
the title on a Move-only screen without a working device.

## Decision

Add the portable `PreGameInputMenu` controller. Its first-boot and recovery
default is `DualShock3`; an explicit valid saved choice may override that
default. The profile order is DualShock 3, Move + Navigation, then Dual Move.

The menu edits only `PreGameSelection`: profile, dominant/attack hand, the
single tracked hand, and Move look mode. It derives the existing
`InputConfiguration` with that profile's canonical default bindings. The
frontend shows only applicable fields:

- DualShock 3: profile and Start;
- Move + Navigation: profile, tracked hand, look mode, and Start; and
- Dual Move: profile, dominant/attack hand, look mode, and Start.

`profileReadiness` is the shared fail-closed device gate used by both the
pre-game controller and `InputRouter`. Start is disabled until the selected
contract has its required DS3 or Eye/Move/Nav devices and all required Moves
are calibrated. The menu separately identifies connected-but-uncalibrated
Move slots so the frontend can show calibration progress.

Changing profile or a hand assignment requests a tracking-pipeline restart;
look-mode changes do not. Confirm is accepted only while readiness is `Ready`.
It produces one immutable `InputConfiguration` and locks the menu. Later
changes require gameplay input to stop and the pre-game controller to reset;
device loss never chooses a different profile automatically.

Persist only the user's four explicit selections, not copied binding tables or
tuning defaults. `OMPI` schema 1 is a fixed 16-byte, explicitly little-endian
record with magic, version, size, four one-byte enum fields, and CRC-32. Unknown,
truncated-at-the-storage-boundary, corrupt, or semantically invalid records
reset to the DS3 editing default. The PS3 adapter must store the record through
the transactional savedata layer rather than treating successful encoding as a
completed disk write.

Pre-game UI input is independent of the selected gameplay profile. A DS3 is
the preferred menu navigation device, while a frontend may also translate
Move/Nav UI events into the same semantic menu commands. No gameplay profile
filters pre-game navigation before Confirm.

## Consequences

Portable tests cover profile order, field visibility, every missing-device and
calibration gate, invalid frames, hand/look edits, tracking-restart signals,
immutable commit, canonical configuration derivation, record round trips, all
record failure classes, and DS3 recovery. The controller and codec compile and
link under pinned PS3 GCC 13 with warnings as errors.

The portable view model is not yet a rendered OpenMW/MyGUI pre-game page, a
CellSaveData adapter, or a physical calibration result. The exact integration
sequence is in `docs/wp340-openmw-pregame-adapter.md`.

## Revisit trigger

Revisit the persisted schema only when a new user-authored choice cannot be
derived safely from canonical defaults. Revisit menu navigation bindings after
the first physical usability pass, without changing the gameplay profile
contracts.
