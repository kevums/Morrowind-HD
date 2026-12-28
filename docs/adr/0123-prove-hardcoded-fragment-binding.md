# ADR 0123: Prove native fragment binding with a zero-constant program

## Context

WP929 and WP930 changed production WorldLit fragment-only inputs but left the
known triangle byte-identical magenta. WP930 removed `TEXCOORD1`, shadow, and
fog arithmetic from the prediction, leaving a controlled split between
fragment-program binding and delivery of embedded fragment constants to the
RSX-local program copy.

A fragment program whose output is entirely hard-coded can distinguish those
paths. It needs no varying, texture, or runtime constant, while retaining the
same known geometry, vertex program, framebuffer, draw target, and cadence.

## Decision

Compile a new `diagnostic_constant_green.fcg` program that returns
`float4(0,1,0,1)` and declares no uniforms. Add an RPCS3-only WP931 sentinel
that reuses WP907's indexed triangle and WP927's branch-free primary WorldLit
vertex program, but binds the new fragment microcode from RSX-local memory.

Do not bind the production diffuse or shadow textures in this diagnostic path.
Emit one exact trace identifying `diagnostic_constant_green`, zero runtime
constants, and green as the expected color.

Require at least 95 percent green coverage inside the known triangle, a black
absent capture there, and an exact 28,720-pixel magenta-to-green change against
WP928 with no pixels changed outside the triangle.

## Evidence

The strict Cell RSX runtime build and full OpenMW link both succeeded. The
sprxlinker-processed ELF is 56,699,656 bytes with SHA-256
`20d42874f0020573e2f818327d6429a45fbb37c621c38629db8745979b5c34e2`.
The NPDRM SELF is 18,620,048 bytes with SHA-256
`841ee559c48e4d8ba2f1de6fe2cefc7fee86979db840a5dba8094cb2ec3033ea`.
The owner-only stage contains 373 files, links rather than copies Kevin's GOTY
data, and excludes game content from its payload manifest.

The accepted static-interpreter run is
`reports/runtime/wp931-owned-goty-single-player-worldlit-hardcoded-green-fragment-rpcs3-0001`.
It completed in 357.926 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, and submitted seven controlled draws from
one geometry upload. No vertex-program abort, fragment-program failure, or FIFO
failure was observed.

The TTY contains
`OPENMW_PS3_WORLDLIT_FRAGMENT_BINDING schema=1 program=diagnostic_constant_green constants=0 expected_color=green`.
The present frame SHA-256 is
`841f33c56bc2a67b03cef06547b464f22878f9c0635bb4631c34082364b5a40d`.
Of the 28,720 exact triangle pixels, 28,688 are confidently green. Compared
with WP928's magenta reference, all 28,720 triangle pixels changed and no pixel
outside the triangle changed. Both the verifier and comparator pass.

All 11 focused WP931 Python tests, 158 WP8 tests, 125 WP9 tests, and 21
standalone WP929-WP931 verifier/comparator tests passed, for 304 unique focused
renderer tests. The complete compiled host suite passed all 32 tests, including
the three live OSG bridge tests.

## Consequences and boundary

WP931 proves that a distinct native fragment program can be loaded from its
RSX-local copy and can replace the prior fragment result at exactly the expected
pixels in RPCS3. Together with WP928-WP930, this localizes the remaining
production fragment mismatch to embedded runtime constant patching or its
visibility to RSX, rather than program selection or fragment-stage execution.

The next independently testable gate is a constant-delivery repair or A/B that
retains the production `world_lit.fcg` program and makes a fragment-only
constant prediction visible. Ordinary owner-world visibility must still be
retested after that controlled gate.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP931 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
