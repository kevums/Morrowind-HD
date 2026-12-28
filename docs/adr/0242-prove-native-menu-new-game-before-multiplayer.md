# ADR 0242: Prove native-menu New Game before multiplayer

## Context

WP-1065 made OpenMW's authentic Morrowind title menu authoritative on PS3 and
removed the visible blue selector from product boot. The next single-player
gate was not whether a developer option could force a cell, but whether user
input on the stock `New` item would enter OpenMW's normal new-game state path.

The RPCS3 TTY file is exclusively locked while this emulator build is running.
The generic runner therefore could not see the new-game and cell-transition
lines live, even though the guest continued rendering. After a normal emulator
close released the log, the original evaluator also rejected four
`CELL_ENOMEM` allocation attempts that had demonstrably recovered before the
native-world marker. Its New Game regex additionally expected an unprefixed
line, while OpenMW emitted its normal timestamp and severity prefix.

## Decision

Require an observed virtual-pad Cross action on the focused native `New` menu
item, then require the released evidence to contain exactly one new-game start,
at least one interior transition, and the canonical `Imperial Prison Ship`
cell. Reject legacy selector frames, selector automation, failed new-game
records, and the historical forced `Unknown Shipwreck, Cabin` route.

Treat allocation failures as recovered only when the same run subsequently
produces the native-world marker with positive draw and geometry-upload counts.
A normal, peaceful emulator close after that marker must not erase an already
observed engine-loop boundary. Preserve the generic runner's original outcome
in WP-1066-specific base fields, while making the accepted WP-1066 result report
the stronger post-run evidence.

## Evidence

The accepted RPCS3 run is
`reports/runtime/wp1066-native-menu-new-game-rpcs3-0004`. Codex visually
observed the native Morrowind menu, a Cross input on `New`, the `Loading Area`
screen, and then the character-name prompt over rendered wooden geometry in the
Imperial Prison Ship. The released TTY independently records `Starting a new
game`, `Changing to interior`, and `Loading cell Imperial Prison Ship`.

The native-world marker records 370 leaves, 369 mapped draws, 369 submitted
draws, and 1,918 geometry uploads. Four allocation retries precede that marker;
no non-recoverable fatal pattern follows, and OpenMW quits peacefully when the
emulator is closed. Sixteen focused WP-1065/WP-1066 host tests pass along with
PowerShell parser, JSON, and diff checks.

## Consequences and boundary

Native-menu New Game to the opening single-player interior is closed in RPCS3.
This is implementation evidence, not physical-PS3 proof. Character creation was
not completed, Load still needs a controlled save fixture, and the known blank
exterior beyond the bridge remains open. Multiplayer stays parked until those
base single-player gates are addressed. WP-1066 creates no hardware package and
requests no hardware test.
