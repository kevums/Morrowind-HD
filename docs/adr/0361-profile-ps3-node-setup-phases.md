# ADR 0361: Profile PS3 node-setup phases

## Status

Diagnostic complete. No production behavior or hardware package is changed.

## Context

After WP1239 reduced semantic texture-type setup, OSG graph construction remained the actionable distant-object load cost. WP1240 divides node setup into creation, metadata, extra-data scanning, policy, updater allocation, special-node work, child dispatch, root dispatch, and tail work.

## Evidence

The RPCS3 static-interpreter diagnostic covered 42 distinct models, 376 nodes, 184 geometries, and 438 properties. It preserved all 108 distant instances, compact water, fixed-UI stereo, direct save reads, the 12,582,912-byte memory floor, and zero fatal lines.

Measured node setup totaled 19,086 microseconds. Metadata was the largest slice at 10,836 microseconds (56.8%), followed by node creation at 2,676, child dispatch at 1,496, updater allocation at 1,369, and root dispatch at 1,333 microseconds.

## Decision

Use metadata as the next profiling target. Remove the WP1240 timing overlay from the active source after collecting the evidence; keep WP1239 as the production baseline.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical PS3 frame time. WP1214 has no software mouse. WP1216 remains the first cursor-enabled hardware package and the physical stereo-test prerequisite.
