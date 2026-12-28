# ADR 0233: Bound headless OSK name fallback to RPCS3 diagnostics

- Status: accepted emulator implementation evidence
- Date: 2026-08-26
- Work package: WP-1054
- Production target behavior changed: none; diagnostic stage only

## Context

WP1053 proved that canonical single-player reaches the Imperial Prison Ship,
keeps world and audio startup stable, and opens, loads, and unloads the PS3
on-screen keyboard. RPCS3 no-GUI then closes the OSK with result 2, so the
emulator could not answer whether OpenMW accepts the returned text and advances
the character-creation state.

A GUI-driven emulator run was not used because RPCS3 first-run setup asks the
operator to attest that they read its quick-start guide. The diagnostic still
needed the real OSK lifecycle so that bypassing OSK initialization could not
hide the memory and callback boundary under test.

## Decision

When, and only when, the fixed
`/app_home/openmw/wp1054-canonical-name-commit.enabled` sentinel exists, SDL
queues the seven-byte diagnostic name after a real OSK unload that produced no
nonempty normal result. It queues text before Return press/release. A valid
nonempty OSK result always has priority over the fallback.

OpenMW emits PS3-only markers when the name is committed, when chargen advances
to stage 1, and if the later race dialog becomes visible. The marker records
only the byte count, never the player name.

Keep the memory-safe immediate framebuffer diagnostic. Do not retain WP1052's
delayed readback allocation in this combined run: a rejected A/B captured a
strong nonblack cabin frame but made `boat_waves.wav` fail with
`std::bad_alloc`. Instead, require current-run world presentation, all GOTY
masters, single-player handoff, stable audio memory, real OSK lifecycle, name
commit, and state advancement, while pinning the hash-verified WP1053 nonblack
cabin evidence.

## Evidence

RPCS3 evidence `wp1054-owned-goty-canonical-name-commit-rpcs3-0001` performs
normal New Game, loads `Imperial Prison Ship`, submits 469 world draws, skips
the TES3MP network layer, opens/loads/unloads the OSK once, queues one marked
diagnostic name, commits seven bytes, and advances character creation to stage
1. It has no OSK-open failure, `std::bad_alloc`, or fatal line. The inherited
nonblack cabin result and TTY from WP1053 are verified by exact SHA-256 before
staging WP1054.

The full Cell image passes strip, `sprxlinker`, NPDRM SELF creation, and all 640
imports. Sixteen focused contract tests pass.

## Consequence and boundary

RPCS3 now proves the OpenMW text-to-name-to-chargen transition. This is not a
production input substitute, physical PS3 proof, race-selection proof, or
character-creation completion claim. No hardware package is created or
requested.

The next single-player gate must move through the ordinary prison-ship path and
doors until the race dialog appears. TES3MP-specific implementation remains
parked, and CECHA/B remains deferred.
