# ADR-0333: Submit fixed stereo UI through one RSX MRT draw

## Context

WP1206 established a correct zero-disparity HUD by deferring MyGUI until both
perspective eyes had rendered, then replaying every fixed-UI packet once into
each eye surface. Physical PS3 testing confirmed that the HUD and stereo depth
were correct, but reported poor frame rate and very slow exterior loading.

WP1207 and WP1208 removed repeated distant-reference distance and model-path
work without changing the observed RPCS3 exterior-loading timeline. The WP1209
SBS checkpoint submitted 2,849 logical UI draws to each eye. Those draws have
identical geometry, texture, scissor, blend state, and screen position; only
their existing destination color differs because the world images remain
independent.

## Decision

Retain two independent OpenMW perspective traversals and eye render targets.
For a fixed-UI routing plan that targets both eyes with identical viewport and
scissor state, bind the left and right eye color buffers as RSX MRT0 and MRT1
and submit the packet once. A dedicated fragment program writes the same UI
color to `COLOR0` and `COLOR1`; blending remains enabled independently on both
targets, so transparency composes over each eye's own world pixels.

Keep the previous two-draw route as the fail-closed path for any routing plan
that is not an exact left/right fixed-UI pair. Perspective world, terrain, sky,
water, shadow, and presentation draws never enter the MRT optimization.

Expose cumulative MRT physical-draw and saved-draw counters in the existing
native-world presentation trace. The inherited fixed-UI image comparison and
independent-eye gates remain mandatory.


## Evidence

The pinned PS3 toolchain compiled the two-output Cg fragment program and linked
the complete OpenMW ELF. RPCS3 evidence in
`reports/runtime/wp1210-stereo-ui-mrt-rpcs3-0002` observed:

- 2,597 logical fixed-UI draws in each eye;
- 2,597 physical MRT draws and 2,597 avoided second-eye submissions, exactly a
  50% submission reduction;
- six independent world draws in each eye;
- fixed-UI overlap of 0.9992965177629265;
- 108 accepted distant-object instances and 185 resolved-model cache hits;
- 18,128,896 minimum available bytes and zero fatal lines.

The save-safe v2.23 package contains 406 files and no saves, Bethesda masters,
or mod archives.


## Consequences

This reduces fixed-UI command generation, shader/texture rebinding, geometry
submission, and RSX work without allocating another full-size render target.
It does not reduce the two required perspective-eye traversals or the amount of
terrain and object data streamed. RPCS3 wall-clock launch time is dominated by
the static interpreter and scripted waits, so it is not evidence of a hardware
frame-rate or loading-time improvement.

Physical PS3 testing must confirm MRT blend behavior, HUD presence in both
eyes, settled frame cadence, and whether the freed frame time improves exterior
streaming. If physical RSX rejects or mis-blends the second target, revert only
the MRT route while retaining the counters and prior two-draw fallback.
