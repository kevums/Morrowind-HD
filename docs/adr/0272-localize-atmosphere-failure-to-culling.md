# ADR 0272: Localize atmosphere pass-0 failure to culling

## Decision

Treat back-face culling as a proven blocker for the missing atmosphere pass at
the current PS3 renderer boundary. WP1108 disables both culling and blending
for a diagnostic atlas and shows the production sky fragment program and a
known constant fragment program writing the expected pixels with ordinary
LEQUAL depth and with depth disabled. Because the successful atlas also holds
blending disabled, WP1108 does not establish cull-disable as a complete
production repair by itself.

The next production candidate will disable culling only for atmosphere pass 0,
which isolates whether alpha blending is an additional blocker.
Clouds and ordinary world geometry retain their existing cull modes. WP1108 is
diagnostic evidence only and does not itself change the release renderer.

## Evidence

At the settled Seyda Neen panorama, WP1108 passively captures the control frame
and draws the same atmosphere pass-0 packet into four 320-pixel bands with
culling and blending disabled: production fragment with LEQUAL, constant
magenta with LEQUAL, production fragment with depth disabled, and constant
magenta with depth disabled.

All four bands write output. The two production bands write only sky blue
`RGB(117,160,215)` over 100,406 and 102,119 pixels. The constant bands write
only `RGB(255,0,255)` over 102,160 and 100,472 pixels. The atlas differs from
the passive control in 405,157 pixels. By contrast, WP1107's same pass-0 packet
with back-face culling changed zero pixels under all depth/blend conditions.

This establishes that the vertex path, production fragment program, color
surface, and LEQUAL depth path can all produce atmosphere output when culling
and blending are disabled. It proves that the attempted winding state is not a
safe repair. A two-sided atmosphere dome is the next isolated production test;
blending must remain an explicit open variable until that run completes.

The panorama still shows textured land, buildings, dock structures, and an
NPC. RPCS3 remains implementation evidence only. No WP1108 hardware package is
created or requested. Foliage, broad-world coverage, physical single-player
start-to-visible-world, and the separately open/deprioritized TES3MP gate remain
unproved.
