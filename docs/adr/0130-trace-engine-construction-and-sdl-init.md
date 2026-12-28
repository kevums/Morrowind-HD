# ADR 0130: Trace engine construction and SDL initialization

## Context

WP943 single-player returned to XMB after Start Game on physical PS3. Its
byte-exact WP942 engine trace reached `ConfigurationManagerComplete` but not
`EngineConstructComplete`. The current renderer handoff attempt completed,
and the native RSX initialization trace again completed all 27 records.

`OMW::Engine` construction performs a small set of member initializations and
then initializes SDL video, controller, joystick, and sensor subsystems. Static
inspection of the pinned PSL1GHT SDL2 implementation shows that its video
driver calls `rsxInit()`. At this point OpenMW's native renderer already owns
an initialized RSX context, making duplicate SDL video initialization a
physical-only failure candidate.

## Decision

Add a durable schema-1 trace at
`/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt`. Record ordered
boundaries around engine allocation, early member initialization, the two OSG
format operations, constructor-body entry, SDL flags and prior state,
`SDL_SetMainReady`, entry and return from `SDL_Init`, constructor completion,
and allocation completion or exception.

Do not change SDL or RSX ownership in this diagnostic iteration. Preserve the
existing constructor behavior so physical evidence can distinguish a crash
inside `SDL_Init` from an ordinary SDL error return or an earlier allocation.

## Evidence

The WP943 physical capture is archived at
`reports/runtime/wp943-hardware-xmb-0001`. Its six valid engine records end at
`ConfigurationManagerComplete`; its current WP625 attempt ends with
`begin_return=1`.

The exact WP944 EBOOT
`8af139c80f1ae181d79ac416ee41d762a60a766bb79f60ed12e83bfda4920d41`
passed the forced-1080p static-interpreter RPCS3 gate at
`reports/runtime/wp944-owned-goty-engine-constructor-trace-rpcs3-0001`.
All 15 constructor records completed with `SDL_Init` returning zero. The same
run reached `Engine::go()`, loaded all owned GOTY masters, activated `Unknown
Shipwreck, Cabin`, presented 15 world draws with 342 geometry uploads, and
produced an independently verified 1280x720 readback with 8,840 nonblack
pixels. No fatal or `ENOMEM` lines were observed.

## Consequences

RPCS3 cannot decide whether a duplicate SDL/RSX initialization terminates the
application on physical PS3. One exact single-player diagnostic package is
therefore justified. RPCS3 remains implementation evidence only. The physical
single-player visible-world gate and the separately tracked, physically
untested TES3MP visible-world gate both remain open. CECHA/B remains deferred.
