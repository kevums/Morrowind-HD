# ADR 0090: RPCS3 remote-actor framebuffer A/B diagnostic

## Decision

Add an owner-only, RPCS3-only diagnostic that captures adjacent native
framebuffers with the updated stock-TES3MP remote actor first present and then
suppressed. The diagnostic is enabled only by the staged
`/app_home/openmw/wp898-remote-actor-ab.enabled` sentinel. It does not change
ordinary builds or the frozen physical-hardware target.

The present frame retains the actor's real OSG geometry, model-view transform,
projection, and native WorldLit submission. To distinguish geometry delivery
from the still-unproved ordinary texture and lighting result, the diagnostic
replaces the actor texture with one white texel, forces emissive magenta, and
disables alpha rejection, culling, and depth test/write. The following frame
suppresses only draws carrying the exact updated remote-actor provenance tag,
including its shadow draws. Both captures use the existing tiled RSX readback
path and release their readback allocation after use.

The acceptance gate joins the two frames by the first updated WorldLit draw's
sequence and projection hash. It records the complete projection-plus-model-view
hash as a diagnostic but does not require it to remain stable because the actor
continues to animate between frames. An independent PPM verifier requires a
nonzero, bounded, spatially localized difference.

## Evidence boundary

The accepted static-interpreter RPCS3 transcript captures 1280x720 present and
suppressed frames with the same first draw sequence (`7`) and projection hash
(`11a107ac15cb05cb`). Twenty-one diagnostic actor draws use one audited white
texture upload. The frames differ at 2,641 pixels in a 130x243 bounding box;
2,132 of those pixels lie in the upper 540-line world region. The present and
suppressed PPM SHA-256 values are respectively
`6a85049d1299122a047491cc502c3bc02f6e0e55a0de9ab5237fd48235eefb38`
and
`2f8d0e21995ab56a617be342c62b3d00d2cdf34494dcba4713808fdc43f36a1e`.

This proves in RPCS3 that transformed remote-actor geometry can reach native
framebuffer pixels through the shared OSG/RSX path under the audited diagnostic
material. It does not prove that the ordinary textured WorldLit actor or owner
world is visibly correct. In fact, the earlier unmodified actor A/B attempt was
pixel-identical, so normal textured world visibility remains the next shared
renderer gap rather than being silently promoted to passed.

RPCS3 is implementation evidence, never physical proof. Kevin has never seen
in-game geometry on physical PS3. No WP-898 package exists and no hardware test
is requested. WP-891 v1.71 remains the frozen physical target with its result
pending. Single-player and TES3MP physical start-to-visible-world gates remain
separately open, and CECHA/B work remains deferred.
