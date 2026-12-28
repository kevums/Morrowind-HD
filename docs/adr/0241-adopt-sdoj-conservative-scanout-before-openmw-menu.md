# ADR 0241: Adopt SDOJ's conservative scanout before the OpenMW menu

## Context

WP-1065 replaces the visible blue PS3 pre-game selector with OpenMW's stock
loading and main-menu path. The saved PS3 display and graphics preferences still
have to be applied before SDL/OpenMW adopts the native RSX context, but a
headless boot profile previously configured and registered its buffers without
ever flipping one. That left the first scanout ownership transition to the much
larger engine startup path.

The sibling SDOJ PS3 port already contains a narrowly relevant native presenter
sequence. In `legacy-ps3/source/rsx_present.c` lines 5175-5220 it initializes
RSX, reads the active video mode, waits for RSX idle, configures video, re-reads
video state, registers two cleared buffers, enables VSYNC, and completes one
initial black flip. Only after that flip does it load its title and frontend
assets. `work/sdoj-ps3/PACKAGING.md` lines 73-87 separately records its native
logical composition through an RSX texture/quad pass into a 720p presentation.

The SDOJ source and packaging records audited for this decision have SHA-256
`02c9bbc57a84a7c902c165d38ff1753f3e099c9c4f687580d0b8a7d9fa031c78`
and
`27aab8b7d95638297d78e09afe655d03529b5543d3c516783e642cc4c3275a3e`,
respectively.

## Decision

Adopt only SDOJ's boot-transition invariants in the shared OpenMW PS3 display
path:

1. wait for RSX idle before `videoConfigure`;
2. query and validate the configured video state again;
3. clear and register the native buffers;
4. present exactly one black frame before handing the RSX context to OpenMW.

The headless profile still loads and migrates the saved PS3 preference record,
but it forces the startup session to single-player and the effective input
profile to DualShock 3. It draws no selector frames, performs no pad polling,
and starts no network session. OpenMW remains responsible for loading its own
assets and presenting its stock main menu.

Do not copy SDOJ's 360x640 portrait geometry, shaders, frontend assets, or game
specific composition policy. OpenMW retains its 1280x720 surfaces, shared RSX
renderer, saved stereo layouts, fixed UI routing, and OpenMW/MyGUI menu.

## Evidence

The focused WP-1065 source and stage contracts require the video confirmation,
single black present, `selector_presented=0`, `pregame=0`, forced single-player
session, forced DualShock 3 binding, no route-automation sentinels, and
`skip-menu=false`/`new-game=false`. Ten focused host tests pass.

The accepted RPCS3 run in
`reports/runtime/wp1065-owned-goty-native-menu-boot-rpcs3-0002` records exactly
one native boot profile and one headless game-shell begin, zero selector frames,
zero selector automation records, zero automatic new-game starts, a complete
renderer handoff, loaded `Morrowind.esm`, a surviving engine loop, and no fatal
or Cell ENOMEM lines. The first v1 visual inspection exposed that the historic
low-byte `0xff` framebuffer clear appeared blue in scanout order; v2 uses zero
words for an unambiguous black ownership frame.

The retained v2 screenshot `menu-visual.jpg` visually confirms the authentic
Morrowind title background and New, Options, Credits, and Exit buttons. Load is
correctly absent because the clean staged profile has no saves. The blue
selector and solid-blue ownership frame are absent. This is emulator evidence;
it does not establish physical-PS3 behavior.

## Consequences and boundary

The first visible game-owned image after the black ownership frame can now be
OpenMW's loading/menu UI rather than the blue selector. Saved graphics,
presentation filter, stereo layout, and stereo depth remain available for later
integration into OpenMW's Options screen.

The legacy blue selector remains available in source as a diagnostic fallback
but is not called by the product boot path; normal dead-code elimination may
remove it from a single-player product image. Multiplayer remains parked until
the base single-player menu and world path are proven. New Game, Load, ordinary
gameplay, the blank exterior beyond the retained bridge corridor, and physical-
PS3 menu behavior remain separate open gates. No WP-1065 hardware package or
hardware test request is authorized by this decision.
