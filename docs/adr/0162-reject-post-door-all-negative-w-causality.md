# ADR 0162: Reject post-door all-negative-W causality

## Status

Accepted for WP-983.

## Context

WP-982 proved that the post-door mixed-W ordinary WorldLit set contributes the
detached shipwreck silhouettes, but suppressing it is not a repair. The next
bounded hypothesis was the only observed post-door perspective identity whose
372 referenced clip-space W values were all finite and negative. Initial
experiments were not comparable because that identity appears only after the
camera enters third person, while the original control remained first person.

## Decision

Add release-disabled control and guard sentinels that share one Cell image. Both
use the normal SDL right-stick route to OpenMW `A_TogglePOV` twice after the
ordinary cabin-door transition. Capture neither result until a dedicated
marker proves that both POV cycles completed. The control retains candidate
repeats; the guard suppresses candidate repeats before native backend submit.
Every first observation, all other WorldLit geometry, and all terrain and
environment routes remain unchanged.

Reject the guard as a production change. The candidate is the same 107-vertex,
372-index identity in both modes, with projection hash `11a107ac15cb05cb`,
matrix hash `d4b4570bac4089bd`, zero positive W, 372 negative W, and zero
near-zero W. It occurs only in the third-person/player-camera path. More
fundamentally, the convex hull of a primitive whose vertices all have W below
zero cannot intersect the canonical homogeneous clip volume: every convex
combination also has negative W, while simultaneous `-W <= X <= W` is
impossible for negative W.

Do not attribute a full-frame A/B delta unless the captures share an exact
presentation and stable clear/fog state.

## Evidence

Accepted RPCS3 evidence pairs control
`reports/runtime/wp983-post-door-all-negative-w-control-rpcs3-0006` with guard
`reports/runtime/wp983-post-door-all-negative-w-guard-rpcs3-0004`. Both execute
the ordinary DualShock 3 `A_Activate` route from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`, then complete the same two normal POV actions. Both
reach 70 unique perspective WorldLit identities at capture: seven cabin and 63
exterior. Each records one repeat of the exact candidate. Control retains it;
guard suppresses it once. Both WP-961 routes pass with eighteen post-transition
world draws and no fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The readback alignment fix is effective: in both traces, cycle-two completion
precedes the WP-983 summary, which precedes the independent door readback. The
captured frames nevertheless occur at 193 and 196 presentations. They differ
at 603,297 pixels, including 538,143 world-region pixels. Of those, 287,321 are
the direct change from control clear color `f5ebe0` to guard clear color
`cee3ff`. Visual inspection finds the same malformed shipwreck silhouettes,
large rock, black lower terrain, and third-person player geometry in both.
Thus the framebuffer difference contains independent timing and clear/fog
state changes and is rejected as causal evidence for the single suppressed
draw.

The linked ELF retains PS3 OSABI `0x66` and the canonical 640-import table.

## Consequences

WP-983 eliminates the all-negative-W player-camera identity as a justified
production target. It does not repair or certify the exterior. WP-984 will
return to observation-only work and audit the ordinary perspective
model-view/projection convention across the OSG-to-RSX boundary using CPU
anchors and native vertex outputs before another behavior-changing A/B.

This decision proves neither physical PS3 operation nor TES3MP hardware
operation. No WP-983 hardware package or test request exists. WP-955 v1.84
remains the pending single-player physical image, and the TES3MP physical
start-to-visible-world gate remains separately open over the shared engine plus
its extra session/network layer. RPCS3 is implementation evidence only.
