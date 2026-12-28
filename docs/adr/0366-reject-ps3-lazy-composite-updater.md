# ADR 0366: Reject PS3 lazy composite updater

## Status

Rejected. WP1239 remains the rolling production source baseline. No hardware update package is created.

## Context

WP1244 found 376 unconditional `CompositeStateSetUpdater` allocations and zero populated updaters across the fixed 42-model distant-object corpus. WP1245 tested a PS3-only lazy allocation: a null `osg::ref_ptr` is passed through the existing property and geometry paths, and one helper creates the updater immediately before the first UV, alpha, material-color, or flip controller is added. Non-PS3 builds retain the original eager allocation.

The candidate compiled all four controller-addition paths, preserved callback selection and ordering, and added a diagnostic count of node opportunities, actual allocations, and controllers.

## Evidence

All three runs observed 376 opportunities, zero allocations, and zero controllers, for 100% allocation avoidance. The longboat contributed 89 avoided allocations per run.

The affected graph totals were 64,915, 76,266, and 80,401 microseconds. Their 76,266-microsecond median is 2.16% slower than WP1239's 74,652-microsecond control median, and only one of three runs improved.

Whole OSG and resource-chain medians were faster, but image-manager time also fell from a 65,947-microsecond control median to 50,809 microseconds. That unrelated variance dominates the broader totals and cannot promote this graph-only change.

All three runs retained 42 prebuffered models and 108 distant instances; compact water, fixed-UI stereo, direct-save-read, and memory-floor gates passed with zero fatal lines. Minimum available memory was 18,128,896 bytes in every run.

## Decision

Reject and reverse the lazy updater candidate. Its signature propagation and added helper did not improve the affected graph slice despite eliminating every measured allocation. Retain WP1244's utilization evidence, but do not spend controller-fixture validation effort on an already slower implementation.

Restore the active source to WP1239 plus the WP1231 small-NIF prebuffer, with all WP1245 and timing overlays absent.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical frame-packed performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo validation.
