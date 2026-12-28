# ADR 0344: Share state after redundant-node removal on PS3

## Status

Accepted as the rolling PS3 source baseline.

## Context

WP1222 measured shared-state deduplication at 33,241 microseconds and redundant-node work at 23,130 microseconds. The standard order shares the full graph before removing empty and redundant nodes. Geometry merging compares StateSet pointers, so state sharing must still happen before `MergeGroupsVisitor` and `MergeGeometryVisitor`.

## Decision

For PS3 distant templates only, run `RemoveEmptyNodesVisitor` and `RemoveRedundantNodesVisitor`, then the unchanged shared-state pass, followed by `MergeGroupsVisitor` and `MergeGeometryVisitor`. Every original pass remains. If redundant-node optimization is disabled, state sharing retains its original position.

## Consequences

The reordered pass reduces the graph searched by the global shared-state manager while preserving pointer canonicalization before both merge visitors. It introduces no persistent allocation and changes no candidate, quality, or visual policy.

The same-backend RPCS3 control/candidate comparison measured 42 cold distant templates. Optimizer time fell from 122,156 to 95,337 microseconds (21.96%), shared-state work fell from 34,827 to 23,690 microseconds (31.98%), and the enclosing cold-template time fell from 532,776 to 509,567 microseconds (4.36%). All 90 flatten passes remained, and program accounting remained exactly 184 requests, 143 hits, and 41 misses.

Both runs loaded the same ordinary save and exterior cell, retained 108 distant objects and both stereo eyes, and reported zero fatal lines. The accepted run retained 17,735,680 available bytes, equal to the WP1220/WP1221 rolling-baseline observation. The 42 WP1223 markers all confirm that sharing ran after redundant-node removal.
