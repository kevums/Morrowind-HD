# ADR 0124: Restore epoch-owned fragment constant patching

## Context

ADR 0020 established a bounded pool of epoch-private fragment-program copies.
Its constants were written directly into the selected copy before that copy was
bound, with retirement preventing the PPU from modifying microcode still in
flight. WP800 later replaced those writes with
`rsxSetFragmentProgramParameter`, which queues inline transfers through the RSX
command stream.

WP929 and WP930 showed that queued fragment-only changes did not affect the
framebuffer in the full OpenMW image. WP931 then proved that the expected
RSX-local fragment-program copy was selected and executed. The remaining
controlled boundary was therefore constant delivery to that private copy.

## Decision

Restore direct PPU writes into the selected epoch-private WorldLit fragment
microcode. Resolve every compiler-provided constant occurrence, halfword-swap
each float word as required by RSX fragment microcode, and reject missing or
out-of-bounds occurrences. Execute a PowerPC `sync` after all constants are
written and before binding the selected copy.

Add an RPCS3-only WP932 sentinel that retains the known indexed triangle, the
branch-free primary WorldLit vertex program, and the production `world_lit`
fragment program. Force only `ambientFloor` to `(0,1,0,1)`, verify its local
microcode words after the write, and emit one exact constant-path trace. The
expected production-fragment output is white because the magenta vertex color
is combined with the forced green ambient floor by the shader's saturating
ambient operation.

Require white coverage across the exact known-triangle footprint and an exact
magenta-to-white change against WP928 with no changed pixels outside that
footprint.

## Evidence

The strict Cell RSX runtime build and full OpenMW image link both succeeded.
The sprxlinker-processed ELF is 56,699,656 bytes with SHA-256
`34d4b02adaf34a331dd99460e5b398e131d4e2c763f364dffdb936f5a38ab20e`.
The NPDRM SELF is 18,621,088 bytes with SHA-256
`ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf`.
The owner-only stage contains 373 files, links rather than copies Kevin's GOTY
data, and excludes game content from its payload manifest.

The accepted static-interpreter run is
`reports/runtime/wp932-owned-goty-single-player-worldlit-cpu-patched-ambient-floor-rpcs3-0001`.
It completed in 357.312 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, and submitted seven controlled draws from
one geometry upload. No vertex-program abort, fragment-program failure, or FIFO
failure was observed.

The TTY contains
`OPENMW_PS3_WORLDLIT_FRAGMENT_CONSTANT_PATH schema=1 path=epoch_cpu_patch sync=1 occurrences=1 local_readback=1 ambient_floor=0x00000000,0x3f800000,0x00000000,0x3f800000 expected_color=white`.
The present frame SHA-256 is
`5422083dcbaf1b935a96b3ebf4819e92074443580b6a4c656653d4cc170f5644`.
All 28,720 exact triangle pixels are confidently white. Compared with WP928's
magenta reference, all 28,720 triangle pixels changed and no pixel outside the
triangle changed. Both the verifier and comparator pass.

All 11 focused WP932 Python tests, 158 WP8 tests, 129 WP9 tests, and 28
standalone WP929-WP932 verifier/comparator tests passed, for 315 unique focused
renderer tests. The six corrected WP130K fragment-handoff tests also passed as
part of a 17-test WP130K/WP932 reconciliation run. The complete compiled host
suite passed all 32 tests, including the three live OSG bridge tests.

## Consequences and boundary

WP932 proves in RPCS3 that the epoch-owned CPU patch plus pre-bind PowerPC
ordering makes a production WorldLit fragment constant visible at exactly the
expected pixels. It resolves the controlled fragment-constant delivery failure
introduced when WP800 changed the established handoff mechanism.

The next independently testable gate is the ordinary owner-GOTY single-player
start-to-visible-world A/B using this repaired runtime without any diagnostic
draw or shader sentinel. That gate remains open until the separate run passes.

This is RPCS3 implementation evidence only. It does not show an ordinary
single-player world, and neither single-player nor TES3MP has displayed in-game
geometry on physical PS3. No WP932 hardware package or request is created;
frozen WP891 v1.71 remains the only pending physical target, and CECHA/B remains
deferred.
