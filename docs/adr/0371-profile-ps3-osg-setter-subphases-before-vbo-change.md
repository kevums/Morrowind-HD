# ADR 0371: Profile PS3 OSG setter subphases before a VBO-path change

## Status

Accepted from WP1289 RPCS3 evidence.

## Context

WP1288 established that empty clock sampling explained only 2.57% of the
measured OSG array-setter intervals. The useful work inside those setters still
needed to be separated before changing the pinned OSG construction path.

## Decision

WP1289 brackets only the 662 vertex, normal, color, and texture-coordinate
setter calls in the unchanged 42-sample distant-object corpus. Inside pinned
OSG, it measures reference/binding assignment, texture-coordinate list growth,
GL-object invalidation, bound invalidation, dispatcher assignment, and VBO
attachment. Every internal phase has an adjacent clock probe, and the existing
outer setter probe remains in place.

The VBO-attachment bucket totaled 12,937 microseconds raw. Applying the same
aggregate average clock cost to every phase invocation estimates 12,584.71
microseconds of VBO work, or 91.08% of the adjusted internal phase total. The
other five phases together account for approximately 8.92%.

No production optimization is accepted yet. The VBO bucket includes guard
checks, `getArrayList` collection and scan, possible VBO construction, and
`setVertexBufferObject` attachment. Prebinding a shared VBO could remove the
repeated scans, but it could also move rather than eliminate attachment cost.

## Consequences

The next diagnostic will split the VBO bucket into guards, array-list
collection, existing-VBO scan, new-object construction, and array attachment.
If repeated collection and scan dominate, a construction-only shared-VBO path
for later normal, color, and texture-coordinate arrays becomes the candidate.
The WP1289 timing overlays are diagnostic only; authoritative OSG and OpenMW
build outputs were restored unchanged.
