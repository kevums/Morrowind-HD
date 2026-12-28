# ADR 0267: Reject the facade-only wide exterior capture

## Context

WP-1090 restored nearby visible scenery but captured almost against the Census
Office door. WP-1091 paused the ordinary controller route at x=-9691, admitted
references in eight-object batches under the existing 8 MiB floor until 76
were resident, and aimed the camera toward the village before readback.

## Decision

Retain bounded stationary settling and controller-driven camera aim. Reject the
captured frame as proof of the broad Seyda Neen environment. Although the
1280x720 frame is coherent and shows the complete Census Office facade, a dock
guard, and part of a second doorway, the nearest building still fills the
view. Terrain, foliage, and several distinct buildings are not simultaneously
visible.

The diagnostic itself passes: 72 visible references activate, resident count
reaches 76, the memory floor never blocks, the office and class-choice route
still completes, and no allocation or fatal event occurs. The next capture
will pause about 420 units earlier on the dock route and use a 92-reference
ceiling, still with eight-object batches and the same memory floor.

## Consequences

WP-1091 is useful implementation evidence but does not close the exterior
environment gate. No physical-PS3 claim, package, or test request is made.
Expansion registration and later multi-cell streaming remain open after a
genuinely broad base-Morrowind view is obtained.
