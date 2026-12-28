# ADR 0355: Reject per-geometry PS3 UV-array sharing

## Status

Rejected. The candidate is not retained in the rolling PS3 source baseline and no hardware update package is created.

## Context

WP1233 attributed 51.30% of measured `NiGeometry` construction time to vertex, normal, color, and UV arrays. A quality-neutral candidate proposed constructing one immutable `osg::Vec2Array` per distinct UV set inside each geometry and reusing it when multiple texture stages selected that set.

## Evidence

The signed WP1234 diagnostic exercised the same 42 distant templates, 184 geometries, and 108 accepted distant instances. It observed 184 texture-coordinate bindings and 184 array constructions: every measured geometry had one binding, including 43 bindings and 43 constructions in `ex_longboat02`. There were zero duplicate bindings and therefore zero reusable arrays.

The candidate retained direct save loading, compact water cadence, fixed stereo UI, the 18,128,896-byte memory floor, and zero fatal lines. Its single-run timing is diagnostic only. Although that run's OSG graph total was below the WP1231 median, the proposed mechanism never fired, so the difference cannot be credited to it and no repeated timing campaign is justified.

## Decision

Do not retain the per-geometry UV-array cache. It adds a temporary vector and reference-count bookkeeping to every measured geometry while avoiding no allocation in the actual distant-object corpus.

Next, split the combined array phase into vertex, normal, color, and UV construction time and record element counts. Select the next optimization from measured work rather than assuming repeated texture-coordinate stages.

## Hardware boundary

RPCS3 establishes the code-path and correctness result, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.
