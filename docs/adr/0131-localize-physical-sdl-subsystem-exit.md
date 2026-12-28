# ADR 0131: Localize the physical SDL subsystem exit

## Context

WP945 v1.78 returned to XMB after Start Game on physical PS3. Its byte-exact
WP944 constructor trace contains 12 valid records: all member initializers and
constructor-body setup completed, `SDL_SetMainReady` completed, and execution
entered `SDL_Init(1090080)`, but the call did not return.

The earlier duplicate-RSX hypothesis does not apply to the exact linked SDL2
archive. Although the unmodified PSL1GHT driver owns an `rsxInit` path, OpenMW
links the validated WP610 external-RSX archive. That archive was compiled with
`OPENMW_PS3_EXTERNAL_RSX=1`; it contains no `initializeGPU` symbol and imports
none of `rsxInit`, `videoConfigure`, or the flip-ownership functions. The
physical failure is therefore somewhere inside SDL initialization, but the
WP945 trace cannot distinguish video/events, joystick, game-controller, and
sensor startup.

## Decision

On PS3 only, preserve SDL's original subsystem order while calling each
subsystem separately:

1. video plus the ignored no-parachute compatibility flag;
2. joystick;
3. game controller;
4. sensor.

Record entry and return for each call in the durable schema-1 trace
`/dev_hdd0/tmp/openmw_ps3_wp946_sdl_initialization_trace.txt`. Preserve the
combined-call cleanup contract by quitting every previously initialized
subsystem if a later call returns an error. Desktop platforms retain the
original combined `SDL_Init` call.

This is a localization change, not a claimed physical fix. It makes the first
nonreturning subsystem explicit on hardware without removing required SDL
functionality.

## Evidence

The WP945 physical capture is archived byte-exact at
`reports/runtime/wp945-hardware-xmb-0001`. Its constructor trace is valid and
ends at `sdl_init_begin`, with requested flags `1090080`.

The full Cell OpenMW link passed with the split initialization path. The exact
WP946 EBOOT
`93dfdee6c6aaa1d86fd79c03bfa063dfbac16644f859963b0c7851cd00835604`
passed the forced-1080p static-interpreter RPCS3 gate at
`reports/runtime/wp946-owned-goty-sdl-subsystem-trace-rpcs3-0002`. All 10 SDL
records completed with zero returns from video, joystick, game controller,
and sensor initialization. The same run completed engine allocation, loaded
all owner-provided GOTY masters, activated `Unknown Shipwreck, Cabin`,
presented 15 world draws with 354 geometry uploads, and passed the independent
1280x720 readback gate with 8,734 nonblack pixels. No fatal or `ENOMEM` lines
were observed.

RPCS3 is implementation evidence only. It cannot identify which subsystem
does not return on physical PS3.

## Consequences

WP947 v1.79 is one SP-only physical diagnostic package containing the exact
RPCS3-tested EBOOT, no Bethesda data, and all four owner-provided `ICONS`
assets. If it returns to XMB, its new trace identifies the first nonreturning
SDL subsystem. TES3MP is deliberately not included or requested because the
shared engine path must be closed first.

The current single-player start-to-cabin gate remains open. Kevin previously
reported seeing possible wooden-door geometry on hardware, but the exact
package and scene attribution are not established, so that observation is
retained without treating the current gate as passed. The separate TES3MP
start-to-visible-world gate also remains open and physically untested. CECHA/B
remains deferred.
