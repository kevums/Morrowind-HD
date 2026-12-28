# ADR 0187: Localize cloud failure to depth test

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1008
- Production behavior changed: no

## Context

WP1006 and WP1007 showed zero full-frame pixel change after front-face inversion
and cull disable. We still needed to distinguish depth rejection from a later
vertex, fragment, texture, or blend failure.

## Decision

For one release-disabled cloud submission, disable culling before both draws.
Submit and capture the control with the existing enabled `LEQUAL` depth test,
then disable only depth testing, submit the exact same packet again, and capture
the variant. Keep every other packet, resource, shader, matrix, target, blend,
weather, and camera input frozen. Restore depth and cull enable afterward.

## Result

The RPCS3 route reaches exterior grid `(16,4)` with 11 post-transition world
draws, no fatal line, and no Cell ENOMEM. The formal verifier passes all 11
gates and independently validates both full-frame payload hashes.

Disabling only depth testing changes 306,280 of 921,600 pixels (33.2335%), with
bounds `[0,0,1279,266]`, maximum channel delta 10, and mean absolute channel
delta 1.33603. The control FNV-1a is `6ddf91c2dbba2722`; the variant is
`663599756b2c3bbd`.

This proves the same cloud geometry, shader, texture, and blend path can generate
framebuffer fragments. The active depth path is the causal blocker. It does not
yet prove that disabling depth is the source-correct production state or that
the resulting cloud appearance is correct.

## Consequence

Audit the desktop/OpenMW sky depth contract, packet lowering, PS3 depth clear,
range, compare direction, and projected cloud depth before adopting a repair.
The next change must preserve source semantics, not simply force depth off.

RPCS3 remains implementation evidence only. WP1008 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.
