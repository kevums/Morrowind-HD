# ADR 0144: Prove PS3 controller roaming across multiple exterior cells

## Status

Accepted for WP965 as RPCS3 implementation evidence on 2026-08-24. This is not physical-PS3 proof, correct exterior-rendering certification, or complete single-player certification.

## Context

WP964 proved one outbound route and a separate reverse route through Azura's Coast, but the cumulative diagnostic chain made later movement depend on several earlier, timing-sensitive framebuffer captures. It also did not independently prove two distinct later views from a single ordinary controller-driven round trip.

Early WP965 iterations showed that the destination view can legitimately contain four submitted world draws while retaining seventeen or more references. A twenty-draw capture threshold therefore waited forever despite stable nonblack presentation. Another rejected run froze in RPCS3 after entering cell `(16,4)` with a null access at PPU address `0x002a1ae8`. The unstripped Cell image resolved that address to `MWRender::TransparentDepthBinCallback::drawImplementation` at the legacy `glBlitFramebuffer` path. The native-RSX PS3 renderer consumes the ordinary render-bin traversal and does not provide that legacy FBO blit dispatch.

## Decision

Make WP965 independent of WP962-WP964 runtime sentinels. Its only in-run prerequisite is the accepted WP961 cabin-door readback; accepted WP963 and WP964 evidence remain explicit external prerequisites.

After the door transition, drive SDL left-stick X through OpenMW's normal movement actions from `(16,4)` west into `(15,4)`, settle after at least 3,500 units, capture the first endpoint, reverse the exact axis, return to `(16,4)`, continue at least 512 units beyond the crossed boundary, and capture the second endpoint. Do not write player position, teleport, or use the engine console.

Require exact cell load/unload and residency-registration counts, repeated activation and retirement on both legs, no memory block, no `ENOMEM`, no `std::bad_alloc`, no fatal diagnostic, and continued presentation after completion. Accept an endpoint capture after four current-frame world draws, while independently rejecting black, flat, or at-least-99-percent-bright world regions and requiring the two SHA-256 image hashes to differ.

On PS3 only, bypass the transparent-depth legacy FBO blit and traverse its render bin once through the normal path. Desktop/OpenGL behavior remains unchanged. The accepted WP965 run did not emit the one-time bypass marker, so this part is source/build evidence plus non-recurrence, not direct execution proof of that branch.

## Accepted evidence

`reports/runtime/wp965-owned-multi-cell-roaming-rpcs3-0011` passes the complete independent gate. The outbound leg displaced 3,502.409 units into `(15,4)`. The reversed leg displaced 2,525.541 units and settled 514.375 units inside revisited `(16,4)`. Cell `(16,4)` loaded twice and unloaded once; `(15,4)` loaded and unloaded once; `(16,5)` was not loaded. Residency registered twice for `(16,4)` and once for `(15,4)`.

The route recorded six outbound activations, six outbound retirements, two return activations, three return retirements, fourteen residency summaries, and twenty-one released mapper objects. No activation was memory-blocked and no allocation or fatal failure was observed. A later presentation at frame 1,560 retained twenty-one world draws.

Both 1280x720 endpoint readbacks pass independent pixel verification and have distinct hashes. The outbound capture contains textured rock geometry and HUD and has SHA-256 `74be647511a0d4357704a98fd79d4261167818853a0a1a9dc22533eb49ca4a8e`. The return capture contains foliage, creature geometry, and HUD and has SHA-256 `5e220815857a4e0db14d45e3e6ac378cde77d52939cb36505d8c0da7702b7ca9`.

The exterior background remains severely overbright and terrain/scenery is incomplete. WP965 therefore closes the independent multi-cell round trip in RPCS3, but not correct exterior rendering or representative-duration sustained roaming.

## Evidence boundary

RPCS3 is implementation evidence only. WP965 does not prove that single-player or TES3MP starts to a visible world on physical PS3. Those physical gates remain separate and open over their shared OpenMW engine, RSX, input, display, and content implementation; TES3MP adds its session/network layer.

WP955 v1.84 remains the only pending physical package. No WP965 hardware package was created or requested, and no CECHA/B work was started.

## Consequences

The next independently testable shared-infrastructure gap is the overbright or absent exterior background and incomplete terrain/scenery visible in both WP965 endpoint captures. Diagnose that in RPCS3 before considering a physical package. Representative save/reload after controller-driven travel remains a later gate.
