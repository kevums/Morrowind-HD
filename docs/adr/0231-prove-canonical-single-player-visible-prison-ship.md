# ADR 0231: Prove canonical single-player visible prison ship

- Status: accepted emulator implementation evidence
- Date: 2026-08-26
- Work package: WP-1052
- Production target behavior changed: diagnostic readback timing only

## Context

Earlier single-player diagnostics forced a known cabin or exterior cell. They
proved useful shared engine, renderer, input, and content boundaries, but did
not prove that base Morrowind's ordinary New Game sequence could construct its
canonical starting scene.

The first WP1052 run removed the forced cell, selected single-player, invoked
normal New Game, loaded `Imperial Prison Ship`, and submitted native geometry.
Its immediate framebuffer readback was nevertheless almost black: only 106
nonblack pixels appeared in the world region. The capture occurred on the
first world presentation while OpenMW's one-second new-game fade was active,
so it could not distinguish a transient fade from persistently black output.

## Decision

When the WP1052 sentinel is present, arm the existing WP800 readback at the
first world presentation and capture it 120 presentations later on a frame
that contains world draws. Do not change production gameplay, cell selection,
rendering, fade behavior, or the ordinary WP800 capture policy.

Stage the owned GOTY content with `skip-menu=true` and `new-game=true`, remove
every forced `start=` setting, select single-player explicitly, and retain no
TES3MP network expectation. Package the full Cell image through the mandatory
strip, `sprxlinker`, and NPDRM SELF sequence and verify all 640 imports.

## Evidence

RPCS3 run `wp1052-owned-goty-canonical-new-game-rpcs3-0004` observes normal New
Game, loads Morrowind, Tribunal, and Bloodmoon, and makes `Imperial Prison Ship`
the first cell. It submits 469 world draws and 263 geometry uploads without a
fatal line or `std::bad_alloc`. The delayed 1280x720 readback contains 803,898
nonblack pixels, including 641,816 in the world region.

Manual inspection of the hash-pinned frame confirms the wooden prison-ship
cabin, Jiub, interior lighting, the name-entry dialog, and the controller
A/OK prompt. The output is not persistently black.

## Consequence and boundary

Base Morrowind's canonical New Game now reaches visibly correct starting-cabin
geometry in RPCS3 without a forced start cell or TES3MP session layer. This is
implementation evidence, not physical-PS3 proof and not a claim that the full
single-player game is functional.

The next observed single-player blocker is precise: opening the PS3 OSK at the
name dialog fails to create its memory container with `0x80010004`. WP1053 will
repair and test name entry and character-creation progress before addressing
ordinary save/load, combat/quest progression, audio certification, or asking
for another hardware run. TES3MP-specific work remains parked.
