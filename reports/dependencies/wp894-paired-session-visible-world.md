# WP-894 paired session-mode visible-world isolation

WP-894 separates the single-player and TES3MP start-to-visible-world gates
without forking the engine path. One 18,591,440-byte EBOOT with SHA-256
`3346f256bdb80fba3cf4f63a781e58c6ecfa0d18558c13e3fc41cebbe69a35ec`
ran in both RPCS3 sessions. The 361 manifest-pinned generated-world files were
identical; the single-player stage added only
`USRDIR/openmw/wp894-single-player.enabled`.

The static PPU interpreter accepted both runs. Single-player committed
`session_mode=0`, emitted the explicit skipped-network result, made no TES3MP
config or packet request, activated the generated interior, submitted one world
draw and 116 geometry uploads, and closed the four-stage presentation trace.
TES3MP committed `session_mode=1`, completed the stock-server startup response,
and reached the same engine/RSX boundary. Both processes remained alive for the
post-handoff observation period with zero fatal lines.

A fresh GCC 13.3 host build passed all 29 compiled CTests, 535 Python tests
passed with no failures, and the complete Cell OpenMW image linked before the
two accepted RPCS3 runs.

This is RPCS3 implementation evidence only. It does not show ordinary GOTY
play, visible remote actors, performance, or physical output. Kevin has never
seen in-game geometry on a physical PS3 in either mode. No WP-894 package was
created and no hardware test is requested. WP-891 v1.71 remains the unchanged
physical target with its result pending.
