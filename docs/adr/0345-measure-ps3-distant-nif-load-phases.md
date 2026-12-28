# ADR 0345: Measure PS3 distant NIF load phases

## Status

Accepted for diagnostic measurement only.

## Context

After WP1223, model loading is the largest remaining cold distant-template phase. The existing `load_us` envelope combines NIF cache lookup and parsing with conversion into an OSG scene graph, including texture and material setup. Those costs require different optimizations.

## Decision

WP1224 adds PS3-only timing around `NifFileManager::get` and `NifOsg::Loader::load` for the existing bounded WP1219 cold distant-template sample. It also records whether the NIF cache hit, root count, and skinning flag.

The optional cache-hit output parameter reports the result of the existing cache lookup. It performs no additional lookup and changes no cache lifetime, rendering, candidate, quality, or visual policy.

## Consequences

RPCS3 measured 42 cold NIF misses totaling 384,492 microseconds inside the 388,036-microsecond outer load envelope (99.09% coverage). NIF cache lookup, VFS access, and parsing consumed 193,594 microseconds (50.35%); NIF-to-OSG graph and resource construction consumed 190,898 microseconds (49.65%). All files had one root, none used skinning, and there were no NIF-cache hits.

One complex template (sample 16, 90 nodes and 43 geometries) consumed 112,327 microseconds: 46,598 in NIF get/parse and 65,729 in OSG conversion. It is the first target for a deeper path/resource correlation rather than applying an unsafe blanket bypass. WP1224 remains diagnostic-only and does not produce a hardware package.
