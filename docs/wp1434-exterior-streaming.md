# WP1434: scenery replacement and streaming cadence

The owner confirmed WP1433 improves building exits on PS3, then reported that
scenery does not reliably return after walking away and back, the swamp beyond
Seyda Neen's bridge is empty, and loading is too slow. This package addresses
ongoing exterior residency rather than changing the accepted New Game fix.

WP1433 already registers deferred references in the active 3x3 exterior grid.
Retirement keeps references registered, and cell unloading removes them until
the cell is loaded again. Its pressure budget admits at most one object each
250 ms. Retained outer scenery can consume the available memory while closer
references remain blocked. An additional cache-cleanup condition only handled
walking grid changes when the configured radius was zero; the shipping radius
is one. These are source findings, not a claim of a complete hardware diagnosis.

WP1434 is one scene-unit rebuild over the exact accepted WP1433 native identity.
It makes the following changes:

- Check residency every 50 ms. Admit up to four objects under pressure, keeping
  the ordinary eight-object ceiling. Stop between insertions after 3 ms of work.
  One expensive insertion cannot be interrupted, so this is not a hard frame cap.
- If a nearby object cannot fit, retire up to eight farthest eligible residents
  and retry the unchanged WP1433 memory guard. Protect actors, the tutorial
  collision skeleton, and objects within 1024 units. A replacement must also be
  at least 512 units farther away than the pending object, to limit churn.
- Keep pending local work eligible even when the stationary settling gate would
  otherwise return. Keep the same activation radii and deferred registrations.
- Reclaim departed-cell caches when the actual 3x3 exterior grid shifts, using
  the established loading-boundary cleanup.

No new background thread, larger draw distance, or reduced memory safety floor
is introduced. This is incremental main-thread streaming. The existing memory
budget still limits the amount of visible scenery; asynchronous decoding and
resource-specific cache eviction remain possible later work.

Host sanitizer tests cover twenty out-and-back tours through a bounded reference
set, reacquisition of the original reference, stationary replacement hysteresis,
protected objects, invalid distances, the time and batch caps, and the unchanged
WP1433 admission tests. Source checks verify the real scene calls the tested
policy and keeps retired references registered. Runtime and hardware evidence
must be recorded separately before describing those routes as successful.

## Owner-stopped observation

The owner requested that RPCS3 stay closed while watching a movie, then asked
development to continue. The WP1434 run was stopped through the existing runner,
the emulator exited, its configuration/profile were restored, and the shared
lease was released. Do not restart RPCS3 without a subsequent user request.

The exact packaged executable booted, loaded the second save, entered the office,
and returned to the exterior. The recorded first office return reached 40 residents
in 2.564746 seconds, versus 8.632725 seconds in the earlier WP1433 observation.
This is a small emulator comparison, not a hardware throughput measurement.
The out-and-back route and bridge/swamp coverage were not completed.

The closed log also exposed four priority replacements and repeated full native
cache invalidation: one retirement could clear 395 geometry and 255 texture
entries. That motivates the selective pruning work in WP1435.

The generic run result remains failed, as the owner stopped it before the planned
capture/finish actions. Its settings mismatch was checked separately: the private
runtime copy only appended the selected character and 720p resolution. Packaged
settings and owner data remain unchanged. See
`reports/input/wp1434-interrupted-runtime-closure-v1.json`; original receipts were
not rewritten.
