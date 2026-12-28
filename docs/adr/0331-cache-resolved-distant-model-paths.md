# ADR-0331: Cache resolved distant-model paths per worldspace

- Status: accepted for hardware performance comparison
- Date: 2026-09-02
- Work package: WP-1208

## Context

The WP1206 physical test confirmed functional 720p frame-packed output, fixed
HUD placement, and acceptable default depth, but reported very slow land and
distant-object loading plus unacceptable overall frame cadence. WP1207 removed
redundant distance calculations, but every selected distant reference could
still repeat record lookup, corrected mesh-path lookup, and VFS LOD resolution
as neighboring chunks were constructed.

## Decision

Add a persistent, mutex-protected model-path cache to each PS3 `ObjectPaging`
worldspace. Key entries by reference ID, content-file index, and requested LOD.
Cache both resolved paths and negative results. Use the cache only for non-active
grid distant chunks; do not change candidate collection, ranking, budgets, or
active-grid behavior. Emit request, hit, miss, entry-count, and coverage markers
for runtime verification.

## Consequences

The WP1208 RPCS3 run observed 238 requests, 185 hits, 53 misses, and 53 retained
entries: a 77.7% hit rate with exact request accounting. It retained 1,518
collected references, 352 selected references, 238 examined references, 108
accepted instances, six world draws per eye, and matching fixed UI. The run kept
18,915,328 bytes available against the 12 MiB floor.

Single-run RPCS3 timestamps were effectively unchanged from WP1207 and remain
subject to emulator and launch noise. This checkpoint proves that redundant path
resolution was removed without reducing coverage; it does not prove that the
physical loading or frame-rate problem is solved. Package v2.21 is therefore a
save-safe hardware A/B candidate.

## Revisit trigger

Revisit if hardware shows no repeat-traversal or streaming improvement, model
resolution inputs expand beyond the cache key, worldspace transitions expose
stale entries, memory pressure becomes material, or profiling confirms stereo's
second cull traversal or mesh realization as the dominant remaining cost.
