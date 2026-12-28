# ADR 0262: Compact PS3 linear keyframes

## Context

WP-1085 measured about 3.56 MB of retained growth while loading the shared
`xbase_anim.kf` holder. About 98.4% was allocated while parsing key maps and
only about 74 KB was released when the raw NIF file left scope. The PS3
quaternion representation was already compact, but the generic float and
vector key record always stored two tangent values even for linear and constant
tracks that never consume them.

## Decision

On PSL1GHT, keep only the source time and value in the primary key vector. This
changes linear float elements from 16 to 8 bytes, vector3 elements from 40 to
16 bytes, and vector4 elements from 52 to 20 bytes. Retain the existing 20-byte
time-plus-binary32-quaternion representation.

For quadratic and TCB maps, allocate a parallel tangent vector and use it in
the unchanged Hermite interpolation formula. Key counts, key order, source
binary32 values, interpolation type, and nonlinear tangents remain intact.
Non-PS3 builds retain their existing layout.

Two accepted warm measurements reduce the first office actor's shared
keyframe lookup by 767,072 and 767,200 bytes, or about 21.56%. Parse-phase,
retained-holder, and peak growth fall by the same amount within 208 bytes. The
three required office actors, guard and door route, and 4096/2048 native cache
capacities remain present.

## Consequences

Retain the compact representation as a lossless shared-engine optimization.
The remaining keyframe-holder growth is still about 2.79 MB. A seven-minute
warm run does not reach the office/class-choice marker and still records
recovered allocation failures, so this change improves headroom without
closing the office, exterior, or ordinary-single-player gates.

No hardware package is created and no hardware test is requested. RPCS3 is
implementation evidence only. Populated exterior, functional office,
character creation, native-menu load, ordinary single-player, physical-PS3
single-player, and TES3MP start-to-visible-world remain open.
