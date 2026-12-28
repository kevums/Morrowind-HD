# ADR 0119: Select branch-free native WorldLit primary lighting

## Context

WP926 proved the indices-one-through-seven point-light primary arithmetic with
a controlled vertex program, but the native runtime still selected the
canonical WP120 `world_lit.vcg`. That shader's bounded point-light loop compiles
to `BRA` and `ARL` instructions. In the accepted WP910 diagnostic the dynamic
vertex-program block aborted in RPCS3 and the known triangle rasterized black.

The pinned 2012 Cg compiler cannot safely compile a literal expansion of the
complete production loop. Three temporary candidates were rejected. Splitting
primary and specular helpers ended with heap corruption and exit 134 after
producing an 8,080-byte program; the dump contained 296 instructions and used
15 temporary registers. A combined literal expansion and a vectorized grouping
both segfaulted with exit 139 and left empty program binaries; their partial
dumps contained 288 instructions with 14 registers and 361 instructions with
17 registers, respectively. None of these candidates was retained.

The canonical shader-pack source and its WP120 lock are historical inputs to a
separate reproducibility boundary, so replacing that source would also obscure
whether the native runtime had changed independently of the locked pack.

## Decision

Compile a separate native-runtime vertex program,
`world_lit_branch_free_primary.vcg`, and select its embedded symbol in both
native WorldLit backends. Leave the canonical
`platform/ps3/shader_pack/sources/world_lit.vcg` unchanged with SHA-256
`7b07413549a5600561f42318484ffc57f7e1a98c85430555ec8f5f3a092570dd`.
The shader pack continues to embed its locked dynamic program; the native
runtime deliberately selects the new override.

Preserve the complete WorldLit input and varying interface. Slot zero retains
directional diffuse and directional specular. Point slots one through seven
use literal primary-light calls, each predicated by
`saturate(pointLightCount - index)`, for ambient, diffuse, position delta,
distance, normalized direction, and attenuation. Point-light specular is
intentionally excluded because the complete literal expansion is not safe with
the pinned compiler.

Accept the reflection produced by the selected arithmetic rather than
requiring constants that Cg optimized away. All positions and diffuse values,
ambient and attenuation indices one through seven, and specular index zero are
required. Uploads for ambient, specular, and attenuation are conditional on a
reflected parameter in both native backends.

## Evidence

The selected source compiles with the pinned `cgc 3.1.0013` tool to a
6,512-byte program with SHA-256
`ac8f808f940d2909abfc34cd5599a16df77bf15c5f177e6c9ba404cb66ae8add`.
Its 10,482-byte dump has SHA-256
`2aff4c1368ee8c7e79bdcbacc1d10c30fac7328905e2cc2439ca8b0754f0c7e8`,
contains 232 instructions, uses eight temporary registers, and contains no
`BRA` or `ARL` instruction. The full locked shader pack still compiles all ten
canonical artifacts unchanged. The Cell RSX target and the full OpenMW image
both link with the override.

The accepted static-interpreter run is
`reports/runtime/wp927-owned-goty-single-player-worldlit-branch-free-primary-rpcs3-0001`.
It completed in 351.077 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, submitted seven diagnostic draws from one
triangle upload, and contained neither the vertex-block abort nor a FIFO
failure.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP924's controlled expected-magenta frame. Compared
with WP910's dynamic-loop black result, all 28,720 known-triangle pixels differ
and zero pixels outside that footprint differ. The selected program produces
28,688 exact-magenta interior or edge pixels; coverage blending accounts for
the remaining triangle pixels. The comparison is classified as
`branch_free_primary_reproduces_expected_magenta_and_replaces_dynamic_black`.

## Consequences and boundary

The native runtime now has branch-free primary-lighting implementation evidence
for directional slot zero and point slots one through seven. The A/B isolates
the vertex program and proves its primary `COLOR0` varying through a controlled
white texture and `ui_textured` fragment program in RPCS3.

This does not validate point-light specular or the production `world_lit.fcg`
fragment path. It also does not show an ordinary owner-world framebuffer:
ordinary single-player remains at zero contribution in its independent A/B.
The next independently testable renderer gate is the production fragment path
using this controlled branch-free vertex input, followed by ordinary
single-player owner-world recovery.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP927 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
