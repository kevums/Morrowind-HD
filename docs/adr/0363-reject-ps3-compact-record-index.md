# ADR 0363: Reject PS3 compact record index

## Status

Rejected as an inactive implementation. WP1239 remains the rolling production source baseline. No hardware package is created.

## Context

WP1241 measured 4,766 microseconds storing 376 NIF record indexes through generic OSG user values. WP1242 intended to test a PS3-only direct field on 334 `NifOsg::MatrixTransform` nodes while retaining generic values for 42 plain root `osg::Group` nodes.

A later compiler-guard audit found that the candidate used `__CELLOS_LV2__`, while the actual PS3 build supplies `-D__PSL1GHT__=1`. The intended field, setter/getter, clone copy, and lookup path were therefore compiled out. Unguarded source restructuring still changed the ELF identity, so the earlier inequality check did not detect the inactive candidate.

## Evidence

The three invalid-candidate graph totals were 92,259, 77,329, and 65,901 microseconds. Their 77,329-microsecond median is retained as historical evidence but cannot be attributed to direct record-index storage because that path was inactive.

The whole OSG and resource-chain medians were faster, but image-manager time also fell from 65,947 to 51,571 microseconds. These values neither validate nor reject the intended optimization.

All three runs passed the inherited correctness gates, retained 42 prebuffered models and 108 distant instances, reported zero fatal lines, and stayed above the memory floor. They prove the invalid build remained runnable, not that direct record-index storage was safe or effective.

## Decision

Reject and reverse the compact record-index overlay. Retain its patch, scripts, diagnostic artifacts, and corrected report as an inactive-guard audit trail. Do not retry the representation change without `__PSL1GHT__`, an active-code identity proof, and a new correctness/performance series. Keep WP1239 and WP1231 in the active source with all timing overlays removed.

## Hardware boundary

RPCS3 establishes relative code-path evidence, not physical PS3 performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and must pass cursor visibility, motion, stereo fusion, and gameplay hiding before physical frame-packed testing resumes.
