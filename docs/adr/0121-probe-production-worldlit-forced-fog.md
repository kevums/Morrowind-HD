# ADR 0121: Probe production WorldLit with forced fog

## Context

WP928 made the complete branch-free WorldLit vertex and production fragment
pair visible in RPCS3, but its magenta framebuffer was byte-identical to the
small UI-fragment control. That result could not independently prove that the
production fragment program, its embedded constants, and the `TEXCOORD1`
view-position input were active after UI rendering.

The production `world_lit.fcg` computes fog as
`saturate((abs(viewPosition.z) - fogStart) * fogScale)` and then blends the
fragment RGB toward `fogColor`. The known WP907 triangle has identity model
view and source `z = 0`, so fog color green, start `-1`, and scale `1` predict
full green independently of the magenta vertex lighting.

## Decision

Add an RPCS3-only WP929 sentinel which retains WP907's indexed triangle,
identity bounds, diagnostic raster/material, and white texture but changes the
native frame state to:

- `fogColor = (0, 1, 0, 1)`
- `fogStart = -1`
- `fogScale = 1`

Keep the normal `world_lit_branch_free_primary` vertex program and production
`world_lit` fragment program. Do not select the UI fragment or add a fragment
shader variant.

Require three independent controls: the native draw trace must contain the
exact IEEE-754 fog words; at least 95 percent of the known triangle must be
green while the absent capture is black there; and the WP928 magenta reference
must change to green at exactly the 28,720-pixel triangle mask with no outside
change.

## Evidence

The full Cell/OpenMW image linked successfully. Its sprxlinker-processed ELF is
56,699,656 bytes with SHA-256
`b73a0a10de80214a5d487036d58e78fe0efa3ac42e134d3f8d542f72d95bcc0c`.
The NPDRM SELF is 18,619,344 bytes with SHA-256
`405b25d3b86f00dc70ccbfa80de9d698da54f2e9b47e259e9541f12f6337cdb1`.
The owner-only stage contains 373 files, links rather than copies Kevin's GOTY
data, and excludes game content from its payload manifest.

The static-interpreter run is
`reports/runtime/wp929-owned-goty-single-player-worldlit-forced-fog-fragment-rpcs3-0001`.
It completed in 356.437 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, and submitted seven controlled triangle
draws from one geometry upload. No vertex-program abort, fragment-program
failure, or FIFO failure was observed.

The native draw trace contains the exact required words:
`fog_color=0x00000000,0x3f800000,0x00000000,0x3f800000`,
`fog_start=0xbf800000`, and `fog_scale=0x3f800000`.

The framebuffer did not satisfy the prediction. Its SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`,
byte-identical to WP928. The exact triangle contains 28,688 magenta pixels and
zero green pixels. The verifier classifies it as
`worldlit_fragment_ignored_forced_fog`; the comparison finds zero changed
pixels and 28,720 missing triangle changes. The WP929 gate therefore remains
failed.

## Consequences and boundary

The negative framebuffer result is retained because it closes an ambiguous
test-design gap: a visible WorldLit pair under zero fog does not prove a
distinct production-fragment state. The failure is downstream of the native
frame-state trace and upstream of the expected fog color. It does not by
itself distinguish fragment-program binding, RSX-local fragment-constant
delivery, or production `TEXCOORD1` consumption/fog arithmetic.

The next independently testable step should remove `TEXCOORD1` from the
equation by forcing a production fragment constant that directly affects RGB,
such as `ambientFloor`, while keeping the same known triangle. Only after that
split should the port change fragment cache or constant-upload policy.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP929 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
