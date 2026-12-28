# ADR 0339: Cache distant-model radius before repeated template fetches

## Status

Rejected after emulator comparison; not promoted to the active source or a hardware package.

## Context

WP1217 measured 678,606 microseconds in `SceneManager::getTemplate` across the first eight distant-object chunks: 97.2% of selection time and 74.5% of total chunk-build time. Of 238 examined references, 127 were rejected by the exact post-template radius test.

## Decision

For the PS3 distant-object route, cache the immutable base bounding-radius-squared value inside the existing resolved-model cache entry keyed by reference ID, content file, and LOD. For later references to that entry, apply the reference scale and the existing radius predicate before requesting the scene template. An early rejection also populates the existing per-reference size cache exactly as the original late rejection does.

Accepted references still request the original scene template and traverse the original copy, merge, and compile paths. Candidate ordering, budgets, and visual policy do not change.

## Consequences

Repeated references to known-small models avoid scene-cache locking and any wait hidden inside `getTemplate`. The outer `ObjectPaging` layout and lock set remain unchanged; a float and validity bit extend the existing cached value. WP1218 telemetry reports hits, misses, avoided template requests, and unchanged candidate coverage so the change can be rejected if the measured benefit is immaterial. The initial v1 implementation added a separate mutex/member and was rejected after reproducible save-load `Invalid argument` failures; schema 2 is the layout-preserving revision.
