# ADR 0236: Preserve chargen collision and throttle low-memory clouds

- Status: accepted emulator implementation evidence
- Date: 2026-08-27
- Work package: WP-1059
- Product priority: base Morrowind single-player
- Production target behavior changed: PS3 chargen residency and adaptive cloud rendering

## Context

The ordinary DualShock 3 X path successfully accepted the selected `Dark Elf`
race in the first WP1059 RPCS3 run. The diagnostic nevertheless failed because
it expected the class-choice screen immediately. Canonical first-time Morrowind
chargen does not do that: it advances creation stage to 2 and returns to the
world so the authored dock and guard sequence can continue.

That return exposed a PS3-specific lifecycle bug. `RaceDialog::onOpen` retired
all non-actor exterior references to make room for the character preview, while
`RaceDialog::onClose` only cleared the suspension flag. Dynamic residency could
not restore the dock because available memory was below its 8 MiB activation
floor. The player and guard therefore lost their walking surface.

Preserving the dock then exposed a separate frame-time and memory problem. With
only 1,024,000 bytes available, the native cloud path tried to lower a
1,048,576-byte texture repeatedly. RPCS3 logged `CELL_ENOMEM`; the game
continued, but retrying an impossible allocation each frame is both unsafe and
expensive.

## Decision

Treat first-time race acceptance as race commit followed by a return to the
world. Continue using `SDL_CONTROLLER_BUTTON_X` through the existing
`RaceDialog` controller handler. Do not call the race setter, GUI callback,
console, or teleport path directly.

While the PS3 race dialog is open, retain the 17 boot-critical ship, plank, and
dock collision references plus both nearby actors. Retire only the one radial
fallback reference. Skip scene preloader/cache maintenance while the modal
chargen world is suspended; no cell motion can make that work useful.

Before lowering the optional native cloud pass, query PS3 user memory once. If
available memory is below 2 MiB, preserve atmosphere and world geometry but
omit the 1 MiB cloud texture/pass for that session. Cache the decision so no
per-frame sentinel or memory retry occurs. The explicit WP1002 cloud-suppression
control remains available for its A/B diagnostics.

## Evidence

RPCS3 evidence `wp1059-owned-goty-canonical-race-selection-rpcs3-0002`
preserved all 17 collision-skeleton references and returned the player to the
dock at Z 113.252 after committing `Dark Elf`. It was rejected because the
one-megabyte cloud allocation produced three gate-visible `CELL_ENOMEM` lines.

Accepted evidence `wp1059-owned-goty-canonical-race-selection-rpcs3-0003`
records one adaptive low-memory cloud decision at 1,679,360 available bytes,
zero `CELL_ENOMEM`, zero `std::bad_alloc`, and zero fatal lines. The ordinary X
press/release commits `Dark Elf`, creation advances to stage 2 with
`next_mode=world`, and the player remains on the dock at Z 112.327. Native-world
presentation/readback, owned GOTY, single-player session, canonical traversal,
collision continuity, and race-selection gates all pass.

The instrumented RPCS3 simulation average changes from 37.288 FPS in the
rejected pre-policy run to 37.916 FPS in the accepted run, a 1.68% increase.
The important deterministic result is elimination of the repeated failed
allocation. Emulator simulation timing is not physical-PS3 frame-rate or
display-FPS evidence.

The Cell build and link pass, the import verifier finds all 640 imports, the
WP1059 overlay reverses cleanly, and 138 focused Python tests pass.

## Consequence and boundary

RPCS3 now proves that ordinary controller input can commit a race and return to
a collision-supported dock through the canonical single-player engine path.
It does not prove the class screen, completed character creation, general
gameplay, or physical-PS3 performance. No hardware package is created or
requested.

The next base-game gate is the authored dock/guard progression from committed
race to visible class choice. TES3MP-specific implementation remains parked,
the live server is preserved, and CECHA/B remains deferred.
