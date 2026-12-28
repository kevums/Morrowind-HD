# ADR 0368: Reject active PS3 compact record index

## Status

Rejected. WP1239 remains the rolling production source baseline. No hardware update package is created.

## Context

WP1241 measured 4,766 microseconds storing 376 NIF record indexes through generic OSG user values. WP1242 attempted to replace that storage on `NifOsg::MatrixTransform`, but guarded the direct field with `__CELLOS_LV2__`; the actual build defines `__PSL1GHT__`, so its intended code was inactive and its timings were invalid for that candidate.

WP1247 repeats the design with `__PSL1GHT__`. Matrix transforms store the index in a direct unsigned field, plain root `osg::Group` nodes retain generic user values, the copy constructor preserves the field, and the record-index visitor selects direct or generic lookup by node type. Non-PS3 behavior remains unchanged.

The diagnostic immediately reads back every store and reports direct, generic, and mismatch counts. This provides runtime proof that the intended candidate—not merely unguarded source restructuring—was compiled and executed.

## Evidence

All three runs verified exactly 334 direct stores, 42 generic root stores, and zero mismatches. The longboat verified 88 direct stores and one generic root. WP1247 therefore corrects WP1242's inactive-guard evidence defect.

The affected graph totals were 80,072, 78,164, and 72,999 microseconds. Their 78,164-microsecond median is 4.70% slower than WP1239's 74,652-microsecond control median, and only one of three runs improved.

Whole OSG and resource-chain medians were faster, but image-manager time independently fell from 65,947 to 55,560 microseconds. That unrelated variance cannot promote a record-index-only change. Minimum available memory improved by 131,072 bytes to 18,259,968 bytes, but the small memory gain does not offset the target-path regression.

All three runs retained 42 prebuffered models and 108 distant instances; direct save reads, compact water, fixed-UI stereo, and the memory floor passed with zero fatal lines.

## Decision

Reject and reverse the correctly guarded compact record-index candidate. The direct representation is now known to be active and correct in the measured corpus, but it does not improve the target graph slice.

Restore all affected source files to WP1239 plus the WP1231 small-NIF prebuffer, remove all timing overlays, and force a complete production rebuild so no diagnostic object signatures remain.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical frame-packed performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo validation.
