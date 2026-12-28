# ADR 0122: Split WorldLit fragment binding from varying-dependent fog

## Context

WP929 forced production fog to green but the known triangle remained magenta.
Although the exact fog frame state reached the native draw, that result still
combined three possible failures: production fragment binding, RSX-local
fragment constants, and `TEXCOORD1` view-position consumption/fog arithmetic.

The same production fragment contains a simpler split. It computes
`effectiveLighting = max(lighting.xyz, ambientFloor)` before sampling shadows
or fog. WP928's branch-free vertex output is magenta. A green fragment-only
ambient floor must therefore make the RGB white without depending on
`TEXCOORD1`: `max((1,0,1), (0,1,0)) = (1,1,1)`.

## Decision

Add an RPCS3-only WP930 sentinel that reuses WP907's known indexed triangle,
white texture, identity bounds, and diagnostic raster state. Keep the vertex
lighting and native frame global ambient magenta. Only while preparing the
production WorldLit fragment variant, substitute
`ambientFloor = (0,1,0,1)` for the normal frame value.

Emit one native constant-selection trace with the exact IEEE-754 words and
`texcoord1_dependency=0`. Keep `world_lit_branch_free_primary` and
`world_lit` selected; do not use the UI fragment or change the shader source.

Require at least 95 percent white coverage in the known triangle, a black
absent capture there, and an exact 28,720-pixel magenta-to-white change against
WP928 with no pixels changed outside the triangle.

## Evidence

Both the strict Cell RSX runtime build and the full OpenMW link succeeded. The
sprxlinker-processed ELF is 56,699,656 bytes with SHA-256
`687a56bf8e35724e24df947f75b480a08fbf9ffa8c81bcab093f523dfce9514b`.
The NPDRM SELF is 18,619,056 bytes with SHA-256
`7431c3fa5087541ca66e1b36559a5f01d0c7737db8ead5b71cd5c9358e7536f3`.
The owner-only stage contains 373 files, links rather than copies Kevin's GOTY
data, and excludes game content from its payload manifest.

The static-interpreter run is
`reports/runtime/wp930-owned-goty-single-player-worldlit-forced-ambient-floor-fragment-rpcs3-0001`.
It completed in 356.019 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, and submitted seven controlled triangle
draws from one geometry upload. No vertex-program abort, fragment-program
failure, or FIFO failure was observed.

The TTY contains
`OPENMW_PS3_WORLDLIT_FRAGMENT_CONSTANT schema=1` with
`ambient_floor=0x00000000,0x3f800000,0x00000000,0x3f800000` and
`texcoord1_dependency=0`.

The framebuffer nevertheless remained byte-identical to WP928. Its SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`;
the exact triangle contains 28,688 magenta pixels and zero white pixels. The
verifier classifies it as
`worldlit_fragment_ignored_forced_ambient_floor`, and the comparator records
zero changed pixels with 28,720 missing triangle changes. The WP930 gate fails.

## Consequences and boundary

WP930 removes production `TEXCOORD1` and fog arithmetic from the WP929 failure.
The remaining controlled split is between production fragment-program binding
and delivery of embedded fragment constants to the selected RSX-local program
copy. A hard-coded fragment program with a distinct output and no runtime
constants is the next independently testable gate. If that program appears,
constant patch/visibility is the defect; if it does not, fragment binding is.

Do not change the fragment cache or constant-upload policy until that program
binding split has evidence. The existing epoch-owned constant architecture was
previously justified by synthetic probe results, but the current full OpenMW
framebuffer does not yet demonstrate its runtime constants.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP930 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
