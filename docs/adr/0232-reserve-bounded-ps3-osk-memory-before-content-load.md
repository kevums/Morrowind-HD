# ADR 0232: Reserve bounded PS3 OSK memory before content load

- Status: accepted emulator implementation evidence
- Date: 2026-08-26
- Work package: WP-1053
- Production target behavior changed: PS3 SDL text-input memory ownership

## Context

Canonical single-player New Game reached the `Imperial Prison Ship` and rendered
the name dialog, but SDL attempted to create the PS3 on-screen-keyboard memory
container only when the field received text input. By then the default Cell
memory pool could not provide the requested allocation and returned
`0x80010004` (`CELL_ENOMEM`).

The public PSL1GHT OSK sample reserves 4 MiB before loading its dialog. Moving
that same reservation to SDL initialization made RPCS3 load the OSK, but the
full OpenMW image then lost enough headroom for cabin audio: one run failed to
load `boat_waves.wav`, and a second aborted after queuing music. Releasing the
1 MiB framebuffer diagnostic before music was insufficient.

RPCS3's OSK implementation accepts the container handle but does not allocate
from or validate its capacity. A smaller reservation can therefore answer the
emulator-side ownership and combined-memory question, but cannot establish the
minimum supported by physical PS3 firmware.

## Decision

On PS3, after SDL initializes physical-keyboard detection, reserve a reusable
2 MiB OSK memory container when no physical keyboard is attached. Preserve the
handle across per-dialog state reset, retry reservation at dialog begin if the
early attempt failed, reuse it after unload, and destroy it during SDL shutdown.
Emit explicit reserve, failure, reuse, physical-keyboard-skip, and destruction
markers.

Keep the canonical stage explicitly single-player, remove the delayed WP1052
readback allocation, and retain the ordinary immediate WP800 diagnostic. The
runtime gate requires the prison-ship world, all three GOTY masters, queued
music and audio stream configuration without a fatal allocation, plus an OSK
open/load with no late-container failure.

## Evidence

RPCS3 run `wp1053-owned-goty-canonical-chargen-rpcs3-0003` reserves 2 MiB at
SDL initialization, performs normal New Game, loads the `Imperial Prison Ship`,
submits 469 world draws, queues music, configures both bounded audio streams,
and records one OSK open, load, and unload. It has no fatal line,
`std::bad_alloc`, or OSK-open failure. Morrowind, Tribunal, and Bloodmoon all
load while the explicit single-player selector skips the network layer.

The full image passes the mandatory strip, `sprxlinker`, and NPDRM SELF
pipeline, and its linked ELF exposes all 640 imports. Thirteen focused contract
tests pass.

## Consequence and boundary

The emulator-side collision between canonical world memory, audio startup, and
OSK allocation is closed. This is not proof that physical PS3 firmware accepts
a 2 MiB OSK container. No hardware package is created or requested.

RPCS3 no-GUI closes the loaded OSK with result 2, so WP1053 does not claim that
a player name committed or that character creation advanced. The next
single-player gate must enter a deterministic nonempty name through a
controlled input path and prove advancement beyond the first chargen state.
TES3MP-specific work remains parked.
