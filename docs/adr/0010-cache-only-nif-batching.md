# ADR 0010: Cache-only NIF conversion and compatible RSX batching

- Status: accepted for the WP-130 route
- Date: 2026-08-13
- Work package: WP-130A

## Context

ADR 0009 selected compact direct render records but left real content decoding,
resolved-state extraction, image correctness, and submission cost unproven.
Morrowind NIFs also use multiple child shapes and repeated texture coordinates;
neither game assets nor generated conversions may enter source control.

The first real fixture contains five shapes and four source textures. Four
visible shapes share an opaque material and resolved depth state. Under pinned
RPCS3, the initial per-shape submission sequence rendered the first shape while
later shapes appeared black. Multiple depth, index, synchronization, material,
and texture-state controls did not change that emulator observation.

## Decision

Use a pinned, host-only NIF decoder to produce resolved, cache-only content. Do
not link that decoder into the PS3 executable. Preserve source provenance and
aggregate measurements in tracked reports, but never track game data, decoded
geometry, converted textures, generated fixture headers, or reference images.

Represent each renderable shape as a logical direct record. Before RSX upload,
group records only when their pass, shader, material, depth, and alpha state are
compatible. For compatible repeated textures, build a cache-only atlas that
expands the required UV tile range, adds wrap gutters, and remaps UVs. Submit the
group as one global-index batch while retaining the logical records for ordering,
validation, accounting, and future scene extraction.

Fail closed when a proposed group has incompatible material, texture, depth,
alpha, or non-contiguous index state. The current WP-130A runtime intentionally
accepts only one shared opaque atlas batch.

## Consequences

- A real Morrowind static object now reaches native RSX without a general GL
  compatibility layer.
- Project Atlas becomes part of the PS3 content-preparation strategy as well as
  a mod requirement, directly reducing texture switches and physical draws.
- The source-controlled baseline remains buildable with no game installation or
  generated fixture.
- Fixture-bearing packages are local research artifacts and are not
  redistributable.
- The one-batch restriction is not a scene architecture. WP-130B must add
  explicit batch boundaries for several objects/materials and validate a small
  lit interior.
- The current extractor starts from cache-resolved NIF shapes. It does not yet
  satisfy the live OpenMW/OSG render-leaf boundary selected by ADR 0009.
- RPCS3 results do not prove physical-console performance or diagnose a hardware
  submission defect.

## Revisit trigger

Revisit the atlas policy if real interiors show unacceptable texture-memory
growth, if transparent ordering requires incompatible grouping, or if physical
hardware proves that smaller state-sorted batches outperform the current
conversion tradeoff.
