# ADR 0295: Restore the first native terrain-blend layer

- Status: Accepted
- Date: 2026-08-30
- Work package: WP-1131

## Context

WP1130 restored a useful 4096-unit view after compressed mip residency recovered RSX memory. The panorama contained terrain, rocks, the ship, water, foliage, and the large marsh tree, but every one of 77 terrain-blend leaves still failed closed with bridge reason 20. Earlier work had reviewed the exact two-texture additive blend contract, but the cumulative single-player stage no longer carried its enable marker.

## Decision

Restore only the previously reviewed first-layer contract through `wp970-terrain-blend-native.enabled`. Keep the same WP1130 executable, 4096-unit view, content, camera route, compressed residency, and input path. Leave the second and third layer markers absent so the first layer can be measured independently.

## Verification

The same-executable RPCS3 A/B follows ordinary New Game through the cabin and into the Seyda Neen panorama. The control rejects 77 of 77 terrain-blend leaves. WP1131 submits 31 first-layer leaves through the dedicated two-texture program and leaves 46 deeper layers rejected. All 31 terrain-base draws remain submitted, cabin presentation remains 469 world draws, and no fatal, `CELL_ENOMEM`, or `std::bad_alloc` appears.

The late exterior frame remains populated at 920,867 nonblack pixels, including 690,724 in the world region. Average simulation cadence is 40.48 updates per second versus 40.33 in WP1130. The pale horizon is essentially unchanged, which is expected: blend passes shade terrain that already exists; they cannot create missing distant land.

## Consequences

The first terrain-blend layer is retained as a correctness restoration without a measurable emulator performance penalty. WP1132 may test the remaining reviewed second and third layers cumulatively before work returns to missing horizon geometry and the zero-leaf native sky route.

This is RPCS3 implementation evidence only. No hardware package is created or requested, and the physical single-player and TES3MP start-to-visible-world gates remain open and separate.
