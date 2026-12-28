# ADR 0383: Reject the dark weighted-terrain candidate

Status: candidate rejected; investigation continues.

WP1301 represents OpenMW's weighted first terrain layer through the native
renderer, and host extraction/lowering plus the PPU compiler checks pass.
RPCS3 nevertheless captures dark, largely untextured ground. The following
15 complete main samples report the expected ten weighted bases and 21 later
layers, demonstrating that submission counters are insufficient evidence of
correct blending or visible texture contributions.

The first main sample is also incomplete, with six base draws, no later layers
and one lowering skip. Preserve the strict audit failure; do not redefine it
around the later successful counts. The captured frame itself has full counts,
so excluding the initial sample would not resolve the visual regression.

Keep the short-distance fog fixture and distant terrain/object paging disabled.
Trace actual blend-map alpha, vertex alpha, sampler/texture bindings and native
fragment/raster behavior before moving to the populated scene or distant land.
The original weighted composition remains the intended behavior; the failed
native implementation is not a reason to accept an unweighted substitute.

All 409 stage payloads, 15 build restorations and the pregame record verify.
General runtime/capture checks pass without faults; the generic final session
summary and the weighted audit failures remain separately preserved. No hardware
FPS, full nearby rendering or production acceptance follows from these results.
See reports/renderer/wp1301-weighted-terrain-base.json for evidence.
