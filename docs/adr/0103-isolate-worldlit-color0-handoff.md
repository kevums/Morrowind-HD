# ADR 0103: Isolate the WorldLit COLOR0 handoff

## Context

WP909 proved that the production `WorldLit` vertex program places the known
triangle correctly when a constant-magenta fragment program ignores every
varying. WP910 retained that vertex program and routed its primary-color
output through the already visible `ui_textured` fragment program and a white
texture. The exact triangle rasterized black. That left the failure between
the `WorldLit` vertex color path and the fragment consumer.

The next split must avoid both the production lighting calculation and its
material/light constants while retaining the same world position transform,
`COLOR0` output semantic, fragment consumer, texture, geometry, raster state,
and native world target. It must also distinguish the production vertex
color input from the output semantic: a constant output does not test the
bound `vertexColor` attribute.

## Decision

Add a pinned diagnostic vertex program that:

- computes clip position from the same `modelViewProjection` matrix;
- computes `TEXCOORD0` from the same texture matrix;
- writes constant opaque magenta to `COLOR0`;
- omits the production normal, vertex-color, light, and material inputs.

The RSX backend selects this vertex program only for the WP911 packet flag,
uses the existing `ui_textured` fragment program and one-pixel white texture,
and binds the known indexed triangle on the same native world target. The
sentinel is
`/app_home/openmw/wp911-single-player-world-diagnostic-color0.enabled`; the
guest marker names both programs, `COLOR0`, magenta, the white texture, draw
counts, and the single upload.

Compare the accepted WP911 present frame directly with WP910's accepted
WorldLit-lighting present frame. The comparison is accepted only if every
changed pixel is inside the predicted triangle, at least 95 percent of the
WorldLit triangle is black, and at least 95 percent of the WP911 triangle is
magenta.

## Evidence

RPCS3 evidence
`reports/runtime/wp911-owned-goty-single-player-world-diagnostic-color0-rpcs3-0001`
used the static PPU interpreter and the exact WP911 EBOOT. The process survived
the 300-second post-session grace period with zero fatal lines. It reported
seven source draws, seven submitted diagnostic draws, one upload, three
vertices, and three indexed elements.

The present frame contains 28,688 magenta pixels in the diagnostic target and
zero black pixels in the predicted triangle interior. The ordinary
single-player owner-world flag remains false.

The direct WP910/WP911 comparison is stronger than the separate A/B
classifications:

- both frames are 1280x720;
- all 28,720 predicted triangle pixels differ;
- zero pixels outside the triangle differ;
- 28,620 WP910 triangle pixels are black;
- 28,602 WP911 triangle pixels are magenta and change black-to-magenta.

The pinned compiler dump reflects `POSITION`, `TEXCOORD0`, and `COLOR0`, the
two matrix constants, and nine vertex instructions. This clears the output
`COLOR0` semantic handoff for this diagnostic program.

## Consequences and boundary

The defect is now bounded to WorldLit's bound `vertexColor` input delivery or
its lighting computation/constants. The next diagnostic should keep the same
world-position program and pass the bound white `vertexColor` input directly
to `COLOR0`. Visible white would clear input delivery and isolate the lighting
calculation/constants; black would identify the vertex-color input path.

This is synthetic RPCS3 implementation evidence. It does not make ordinary
single-player owner-world geometry visible, does not change the separate
TES3MP gate, and is not physical-PS3 proof. Kevin has still not seen in-game
geometry on physical PS3 in either mode.

No WP911 hardware package or request is created. Frozen WP891 v1.71 remains
the only pending physical target, and CECHA/B remains deferred.
