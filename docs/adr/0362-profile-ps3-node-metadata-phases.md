# ADR 0362: Profile PS3 node-metadata phases

## Status

Diagnostic complete. No production behavior or hardware package is changed.

## Context

WP1240 identified metadata as 56.8% of measured node setup. WP1241 divides that slice into billboard callback, name, parent link, root assignment, and record-index user-value work.

## Evidence

Across 42 models and 376 nodes, metadata totaled 11,903 microseconds. Parent linking consumed 5,169 microseconds for 334 links, while generic record-index storage consumed 4,766 microseconds for 376 nodes. Names consumed 899 microseconds; root assignment consumed 24; the sample contained no billboard nodes. The remaining 1,045 microseconds is nested-timer and unclassified overhead.

All inherited correctness, distant-object, compact-water, fixed-UI stereo, direct-save-read, and memory gates passed with zero fatal lines and 18,128,896 minimum available bytes.

## Decision

Do not alter required parent linkage. Test the record-index representation as the next bounded candidate, retaining generic storage for node types that cannot carry a direct PS3 field and retaining unchanged non-PS3 behavior.

Remove all WP1240/WP1241 timing overlays from the active production source after measurement.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical PS3 frame time. WP1214 has no software mouse. WP1216 remains the first cursor-enabled hardware package and the physical stereo-test prerequisite.
