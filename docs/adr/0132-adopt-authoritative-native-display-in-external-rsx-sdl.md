# ADR 0132: Adopt the authoritative native display in external-RSX SDL

## Context

WP947 v1.79 returned to XMB after Start Game on physical PS3. Its durable SDL
subsystem trace contains two valid records: initialization began and entered
`SDL_INIT_VIDEO`, but VIDEO initialization did not return. Joystick, game
controller, and sensor initialization were never reached.

The earlier physical video traces establish an important split. OpenMW
successfully installed and registered 1280x720 RSX buffers, and the later
confirmation observed an actual 1280x720 frame surface. However,
`videoGetState` continued to report resolution identifier `0x01` (1080p)
instead of the requested `0x02` (720p). The external-RSX SDL path still called
`videoGetState` and `videoGetResolution` while creating SDL display metadata.
It also asserted on the returned native state. Those queries are both stale
and outside SDL's ownership contract when OpenMW already owns RSX and video.

## Decision

Expose the dimensions of OpenMW's current native frame surface through the
strong Cell hook `openmw_ps3_sdl_native_display_mode`. In the
`OPENMW_PS3_EXTERNAL_RSX` SDL driver, use that hook to register SDL display
metadata without querying or configuring native video state. SDL remains
responsible for events, input, window metadata, text input, and audio, but it
does not initialize RSX, configure video, submit flips, or infer display
dimensions from stale PSL1GHT state.

Add a durable 31-stage schema-1 SDL VIDEO trace at
`/dev_hdd0/tmp/openmw_ps3_wp948_sdl_video_trace.txt`. It covers SDL core video
setup, PSL1GHT event devices, native-mode adoption, display registration, and
the final return from VIDEO initialization. Any remaining hardware exit can
therefore be localized without another broad trace iteration.

## Evidence

The WP947 hardware capture is archived byte-exact at
`reports/runtime/wp947-hardware-xmb-0001`. Its SDL trace is valid and classifies
as `video_entered_no_return`.

The rebuilt SDL archive imports the OpenMW native-display hook and imports none
of `videoGetState`, `videoGetResolution`, `rsxInit`, `videoConfigure`, or the
flip-ownership functions. The full Cell OpenMW image linked successfully.

The exact WP948 EBOOT
`a310a8d8d7af4c5f1e9bdb9e2c0bcb554d3863711b87ef39ff0ee761df721128`
passed the forced-1080p static-interpreter RPCS3 gate at
`reports/runtime/wp948-owned-goty-sdl-native-display-rpcs3-0001`. All 31 VIDEO
stages completed, the hook returned 1280x720, all SDL subsystems initialized,
all owner-provided GOTY masters loaded, and `Unknown Shipwreck, Cabin`
presented 15 world draws with 339 geometry uploads. Independent 1280x720
readback verification found 7,753 nonblack pixels, including 2,069 in the
world region. No fatal or `ENOMEM` lines were observed.

RPCS3 is implementation evidence only, not physical-PS3 proof.

## Consequences

WP949 v1.80 is one SP-only physical package containing the exact RPCS3-tested
EBOOT, no Bethesda data, and all four owner-provided `ICONS` assets. It targets
the same `Unknown Shipwreck, Cabin` start.

Kevin's subsequent physical test returned to XMB, but its complete 31-stage
VIDEO trace and complete 10-stage SDL subsystem trace prove that this decision
fixed the prior physical SDL boundary. The engine then entered `parseOptions`;
`Debug::wrapApplication` caught a `std::exception` and returned 1. The physical
single-player start-to-cabin gate therefore remains open at a later boundary.
The separate TES3MP start-to-visible-world gate remains open and physically
untested. CECHA/B remains deferred.
