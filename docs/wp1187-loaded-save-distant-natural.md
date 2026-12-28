# WP1187 loaded-save distant-natural checkpoint

WP1187 validates the current renderer's loaded-save exterior settling and the
bounded WP1120 distant-natural residency tier in RPCS3. It is a diagnostic
acceptance, not a production-policy promotion or physical-PS3 claim.

The accepted run is
`reports/runtime/wp1187-loaded-save-distant-natural-rpcs3-0017`. It uses EBOOT
SHA-256
`9169aa3f636317dfeb82353ddf98c8dcc5de49f6362767a5b18e2e2a7702d37c`,
the v2 stage manifest
`b3be71ddf6aef54f2fe7383f892792b73841c95b29bc3ddcb0b4201a3cb14321`,
RPCS3 PPU Recompiler (LLVM), and a two-thread compile cap.

The authentic title-menu route focuses Load by default, presses A without a
D-pad movement, accepts `Autosave.omwsave`, and records no New Game start. The
save loads `Unknown Shipwreck, Cabin`; WP961 then transitions to Azura's Coast.
The run records exactly one
`OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING` marker with
`source=load_game`, followed by exactly one
`OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL` marker.

WP1120 activates 45 references over six bounded updates and settles at 65
residents. Twenty-eight activations are beyond the ordinary 2048-unit radius;
all 28 are marked visible scenery, with no far clutter or actor activation.
The far set includes coastal rocks, menhirs, and barnacles out to 3854 units.
Available memory remains 22,388,736 bytes before and after every update,
`memory_blocked` remains zero, and there are zero ENOMEM, `std::bad_alloc`, or
fatal records.

The exterior framebuffer readback passes at 1280x720 with 914,464 nonblack
pixels and 689,264 nonblack world-region pixels. The observed RPCS3 window
shows land, textured bounded water, dock geometry, HUD, and the activated
natural landmarks at 59.9 FPS. The copied WP800 PPM is an earlier door-transition
frame and is not used as the exterior visual artifact; the final exterior claim
rests on the later readback record plus direct window observation.

The generic WP705 result remains `passed=false` because its reusable session
gate expects a session-ready marker that this loaded-save path does not emit.
That is not rewritten. The renderer-specific verdict comes from the explicit
load acceptance, WP1187/WP1120 markers, residency measurements, framebuffer
readback, and zero-error counts above.

Decision: retain WP1187 as proof that load lifecycle rearming makes the current
distant-natural comparison measurable. Keep WP1120 diagnostic-only until a
movement/retirement pass and physical-PS3 memory/performance run confirm the
same bounds. Continue renderer work with water quality/cost first, then distant
object LOD and retirement while preserving the 12 MiB far-memory floor.
