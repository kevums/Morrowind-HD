# ADR 0243: Retain selective cold-code size optimization without claiming memory completion

## Context

WP1064 reduced the entire OpenMW engine with `-Os` and recovered 4,223,912
loaded bytes, but its instrumented simulation average fell from WP1063's
43.497 FPS to 32.482 FPS.  That 25.3% RPCS3 regression made the whole-engine
profile unsuitable even though it entered the Census Office.  The current
single-player image also contains later native-menu and diagnostic work, so
comparing only against an older executable cannot isolate a compiler-policy
change.

The exterior remains blank beyond the deliberately resident 20-reference
ship/dock corridor.  Single-player entry to the Census Office and activation
of the remaining 296 exterior references are still open gates.  TES3MP work is
parked while those base-engine gates remain open.

## Decision

Compile only 57 cold, template-heavy Lua API registration/type translation
units with `-Os`.  Keep the renderer, world simulation, Lua scheduler,
resource manager, physics, input manager, and all other hot paths at Release
`-O3`.  Retain the patched GCC inline-savres policy and verify every resulting
Cell image has zero out-of-line savres branches.

Also make the PS3 save-load memory trace pass an empty string instead of a null
`string_view::data()` pointer when a record name is empty.  This removes a real
formatting hazard and the GCC warning without changing save semantics.

Measure the compiler policy against an identical-source OFF build before using
older checkpoints for context.  Preserve game geometry, textures, NPCs,
scripts, expansions, and owner content throughout the comparison.

## Evidence

The identical-source OFF image loads 65,876,952 bytes.  The selective image
loads 60,110,920 bytes, recovering 5,766,032 bytes (8.752%).  The full Cell
image passes the inline-savres verifier, `ppu-strip`, `sprxlinker`, all 585
imports, and NPDRM SELF creation.  Six representative hot translation units
have `-O3` and no `-Os` in their exact Ninja commands.

The first RPCS3 run is cold infrastructure evidence: LLVM compilation consumes
about 750 seconds before the guest session begins.  It is not the final runtime
measurement.

The warm run
`reports/runtime/wp1067-owned-goty-selective-cold-size-rpcs3-0002` has no LLVM
compilation.  It follows the ordinary controller-driven route through name and
race selection, crosses the exterior corridor, follows the dock guard, and
presses the customs door.  Its instrumented simulation average is 44.366 FPS,
36.6% above WP1064 and 2.0% above WP1063.  This closes the selective profile's
RPCS3 performance gate; it is not a physical-PS3 frame-rate claim.

The same warm run also falsifies the static memory-completion hypothesis.  It
has only 368,640 bytes available through all seven exterior activation checks
and at the office transition.  All seven updates remain memory-blocked, no new
reference activates, residency stays 20 with 296 dormant references, and the
office does not load.  Sixteen `std::bad_alloc` messages and three recovered
`CELL_ENOMEM` lines occur.  No game content was suppressed to obtain either
the static or runtime result.

## Consequences

Retain the selective cold-code overlay because it is a same-source size win
without the whole-engine performance regression.  Do not describe it as a
complete memory profile, exterior fix, office fix, save/load proof, or
single-player product pass.  Do not create a hardware package or ask Kevin for
a hardware test from WP1067.

The next size iteration must recover at least another 2.50 MiB from additional
cold paths to regain the WP1063 office-memory baseline while preserving the
Release performance floor.  Exterior streaming must then replace the current
all-or-nothing 8 MiB activation floor with a measured progressive policy; code
size alone has not populated the world beyond the bridge.

Physical evidence remains bounded to Kevin's earlier observation of cabin or
door geometry.  RPCS3 evidence does not prove physical single-player or
TES3MP gameplay.
