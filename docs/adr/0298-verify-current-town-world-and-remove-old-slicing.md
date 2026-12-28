# ADR 0298: Verify the current town world and retire the old slicing failure

## Status

Accepted as RPCS3 implementation evidence. Physical PS3 validation remains open.

## Context

The current automated late frame looked south toward the ship and open marsh. It proved near land, water, tree, rock, and foliage rendering, but it could not answer whether the town beyond the bridge was still present. An older WP1121 town-facing frame contained substantial buildings, but six severe horizontal discontinuities duplicated and sliced the middle of the image.

WP1136 reuses the exact WP1135 executable and removes only `wp1121-wide-exterior-marsh-view.enabled`. That restores the existing controller-yaw town target at `(-10453,-71858)` without a direct camera write, teleport, renderer change, residency change, or shader change.

## Decision

Accept the current town-facing route as evidence that the RPCS3 world is no longer blank beyond the bridge. The frame contains the bridge and dock, multiple complete buildings and walls, doors, platforms, an NPC, rope, rocks, foliage, and terrain. It retains 31 terrain-base submissions and 62 of 77 terrain-blend submissions.

The old frame has six adjacent-row discontinuities above the bounded mean-difference threshold; the current frame has zero. The current frame reaches 920,549 nonblack pixels, including 690,315 in the world region, averages 37.98 simulated FPS, and records no fatal, Cell ENOMEM, or `std::bad_alloc` failure.

Do not claim broad-world completion. Flat-blue openings remain between and behind structures, the sky lacks the desktop cloud texture and fog gradient, and additional viewing directions and cells remain uncertified.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove the current world on physical PS3. The physical single-player start-to-visible-world gate remains open, and the TES3MP gate remains separate and parked.
