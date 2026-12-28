# ADR 0260: Localize the office base-animation footprint to shared keyframes

## Context

WP-1078 measured 3.64 MiB of base-animation allocation while constructing the
three required Census Office NPCs. WP-1084 split that footprint across the
existing `Animation::addSingleAnimSource` boundaries while retaining WP-1082's
early SceneManager cache clear, all actors and equipment, and the 4096/2048
native cache capacities.

The trace brackets the door guard, captain, and class-choice NPC separately.
It measures allocator use for the keyframe-manager lookup, per-actor controller
clones, source-list insertion, supported-animation index, controller-source
assignment, accumulation selection, and blend rules.

## Decision

Treat the shared `xbase_anim.kf` load as the next primary memory target. The two
accepted warm observations agree within 320 bytes:

- total base-animation growth: 3,638,352 and 3,638,032 bytes;
- first-actor keyframe lookup: 3,557,536 and 3,557,280 bytes (about 97.8%);
- all three actors' controller clones: 53,296 bytes;
- all three actors' supported-animation indexes: 26,592 and 26,528 bytes;
- all other measured layers combined: under 1 KiB.

The captain and class-choice NPC each add only about 26.9 KiB because they hit
the already-loaded shared keyframe holder. Therefore, optimizing per-NPC maps or
controller clones cannot recover the multi-megabyte margin needed by later
office objects and exterior population.

Do not remove the shared keyframe holder or suppress actor animation: every live
`AnimSource` uses its text keys and controller templates. Instead, decompose the
first cache miss across NIF parsing, `loadKf` conversion, raw-NIF destruction,
and retained `KeyframeHolder` storage. The compact binary32 quaternion-key
representation from WP-1048 remains mandatory and is not regressed.

## Consequences

WP-1084 closes the broad base-animation question and prevents spending further
iterations on small per-NPC containers. WP-1082's early cache clear remains the
only new retained runtime optimization from WP-1081 through WP-1084; WP-1084 is
measurement-only.

The second warm observation reached engine-loop and cell-activation markers at
41.54 simulated FPS with no terminal fatal line, but the automated office/class
route still did not complete and recovered allocation failures remain. The
first warm observation's measurements completed before later fatal allocation
lines. Neither proves a functional office or ordinary single-player gameplay.

No hardware package is created and no hardware test is requested. RPCS3 is
implementation evidence only. Populated exterior, functional office, character
creation, native-menu load, ordinary single-player, physical-PS3 single-player,
and TES3MP start-to-visible-world remain open.
