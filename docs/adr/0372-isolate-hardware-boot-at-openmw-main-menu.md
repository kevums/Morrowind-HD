# ADR 0372: Isolate the hardware boot at the OpenMW main menu

## Status

Accepted for WP1291 hardware testing.

## Context

WP1248, WP1251, and WP1284 through WP1287 froze on physical hardware with a
black screen.  WP1287 correctly configured `skip-menu=false`, but its payload
still inherited six active character-creation route sentinels from the RPCS3
world-path diagnostics.  It also retained both stereo request sentinels.  That
made it unsuitable as a clean test of the path from the native PS3 pre-game
handoff to OpenMW's main menu.

The old raw WP1214 and WP1287 build intermediates no longer matched their
recorded hashes.  The already stripped and sprxlinked WP1287 ELF still matched
its recorded hash and was therefore the trustworthy executable input.

## Decision

Build WP1291 from the hash-locked WP1287 linked ELF.  Apply only equal-length
substitutions for a fresh control-profile key and thirteen fresh durable-log
paths, then create a new NPDRM SELF.  Do not relink or alter code.

Create the hardware stage from the tested WP1287 stage, but remove the six
chargen route sentinels and both stereo request sentinels.  Retain the native
pre-game Single Player handoff required to start OpenMW, require
`skip-menu=false`, forbid `start=` and `new-game=true`, and force the fresh
profile to its 720p60 mono default.  Package verification must explicitly prove
all eight removed paths are absent.

## Consequences

WP1291 tests only whether the native handoff can reach and sustain the OpenMW
main menu.  It does not test entering the game world, frame-packed 3D, or the
software cursor.  A physical pass is required before this image can become a
rolling baseline.  On failure, its unique `/dev_hdd0/tmp` logs distinguish the
WP1291 attempt from every previous installation.
