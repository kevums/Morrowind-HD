# ADR 0021: Scene-neutral live world fixtures

- Status: accepted for the native PS3 world replay probe
- Date: 2026-08-14
- Work package: WP-130L

## Context

The first native live-world fixture was a Census Office snapshot with fixed
counts: 168 geometry resources, 99 textures, 280 packets, and 21,795
triangles. The PS3 probe repeated those numbers as its validity check. That
made the parser appear scene-specific even though the capture format already
validates its magic, schema, section bounds, resource references, packet
records, triangle totals, and exact file length.

The next required gate is an exterior OpenMW frame. A live capture of Seyda
Neen contains 184 referenced geometry resources, 63 referenced textures, 242
accepted world packets, and 23,776 triangles. Hard-coding the interior totals
would reject this valid capture before the native backend could consume it.

## Decision

Keep native-world capture schema 1 scene-neutral. After the shared parser has
validated the complete container, the PS3 probe requires nonzero geometry,
texture, packet, and triangle counts plus an exact agreement between the
header's file length and the linked fixture bytes. Do not duplicate one
scene's cardinalities in the consumer.

Extend the live-cull launcher with an explicit `interior` or `exterior` scene
selector. Interior remains the default. Exterior selects the Seyda Neen start
cell and the bounded exterior startup script while retaining the same
temporary user-data isolation and output-directory contract.

## Consequences

The identical native replay path now consumes both the Census Office and a
6,738,540-byte Seyda Neen exterior fixture. Pinned RPCS3 accepted all 242
outdoor packets with zero draw rejects in three consecutive executions. Each
execution sampled 2,302/2,304 non-clear pixels and produced identical active
sample and image hashes.

The captured perspective frame resolves all three shadow sampler bindings and
all three matrix values, but schema 1 retains only the chosen main-camera
snapshot. OpenMW's orthographic shadow-caster callback invocations are not in
this fixture. The replay therefore uses neutral shadow maps and is not evidence
of live outdoor shadow production or sampled caster depth.

The current captured camera is very close to a wooden Seyda Neen wall. The
retained image proves visible exterior geometry and texturing, not scenic
coverage, distant terrain quality, or performance.

## Revisit trigger

Introduce a bounded producer/consumer capture container only after the live
callback stream identifies the three caster passes and their finite program
requirements. Do not overload schema 1 with inferred caster data. Frame-packed
stereo, frame rate, physical-console behavior, and distant-terrain scalability
remain later gates.
