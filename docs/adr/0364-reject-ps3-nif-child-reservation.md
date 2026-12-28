# ADR 0364: Reject PS3 NIF child reservation

## Status

Rejected. WP1239 remains the rolling production source baseline. No hardware update package is created.

## Context

WP1241 measured 5,169 microseconds in 334 parent-link operations. WP1243 tested a quality-neutral PS3-only capacity reservation on `NifOsg::MatrixTransform`: before recursively attaching children, reserve exactly the serialized `Nif::NiNode::mChildren.size()`.

The first build used `__CELLOS_LV2__`, which is not supplied by this toolchain, and produced a byte-identical copy of the WP1239 diagnostic. That inactive v1 was excluded. The build actually defines `__PSL1GHT__`; the corrected v3 used that guard and produced a distinct raw ELF. An intermediate v2 failed an intentionally strict marker check before packaging and was also excluded.

The guard audit also corrected WP1242: its intended direct record-index field used the same inactive `__CELLOS_LV2__` guard, so WP1242's timings cannot be causally attributed to that field.

## Evidence

The three valid v3 graph totals were 81,939, 75,008, and 70,812 microseconds. Their 75,008-microsecond median is 0.48% slower than WP1239's 74,652-microsecond control median, and only one of three runs improved.

Whole OSG and resource-chain medians were faster, but image-manager and NIF time also varied substantially outside the candidate path. The affected graph slice is the promotion metric.

All three runs retained 42 prebuffered models and 108 distant instances; compact water, fixed-UI stereo, direct-save-read, and memory-floor gates passed with zero fatal lines. The minimum available memory was 17,735,680 bytes.

## Decision

Reject and reverse the child-capacity reservation. Retain its scripts, excluded-build identities, runtime evidence, and report. Keep the accepted WP1239 semantic texture-type cache and WP1231 small-NIF prebuffer in the active source, with timing overlays absent.

Require future PS3-only candidates to use `__PSL1GHT__` and to prove active code generation independently of simple ELF inequality when unguarded source restructuring is present.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical frame-packed performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo validation.
