# ADR 0104: Isolate the WorldLit vertex color input

## Context

WP911 retained the world-position transform and proved that a diagnostic
vertex program can write constant magenta through `COLOR0` to the visible
`ui_textured` fragment and white texture. WP910's production `WorldLit`
vertex program still produced an exact black triangle through that fragment.
The remaining inputs included the bound `vertexColor` attribute and the
production lighting calculation/constants.

The next split must consume a known vertex color without invoking the
lighting calculation. It must retain the same position transform, texture
coordinates, output `COLOR0`, fragment program, white texture, geometry,
raster state, and native world target.

## Decision

Add a pinned diagnostic vertex program that consumes `POSITION`, `TEXCOORD0`,
and `COLOR0`. It computes position and texture coordinates exactly as WP911,
then multiplies the bound vertex color by an opaque magenta mask and writes the
result to output `COLOR0`. The known diagnostic triangle supplies opaque white
at every vertex, so correct input delivery produces the same magenta frame as
WP911; a missing/zero input produces the known black silhouette.

The WP912 RSX path loads this diagnostic vertex program explicitly for every
draw, binds its reflected color attribute to `NativeWorldVertex::color`, and
uses the existing `ui_textured` fragment and one-pixel white texture. The
sentinel is
`/app_home/openmw/wp912-single-player-world-diagnostic-vertex-color.enabled`.
The guest marker records the white input, magenta output mask, both programs,
draw counts, indexed geometry, and upload count.

Compare WP912's accepted present frame directly with WP911's constant-output
present frame. The comparison is accepted only when dimensions and complete
file hashes match and zero pixels differ.

## Evidence

RPCS3 evidence
`reports/runtime/wp912-owned-goty-single-player-world-diagnostic-vertex-color-rpcs3-0001`
used the static PPU interpreter and exact WP912 EBOOT. The process survived the
300-second post-session grace period with zero fatal lines. It reported seven
source draws, seven submitted diagnostic draws, one upload, three vertices,
and three indexed elements.

The diagnostic frame is visible magenta and has SHA-256
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
That is byte-identical to the accepted WP911 constant-`COLOR0` frame; zero of
921,600 pixels differ. The suppressed frames are also identical. Ordinary
single-player owner-world visibility remains false.

The pinned compiler dump reflects `POSITION`, `TEXCOORD0`, and `COLOR0` inputs,
`POSITION`, `TEXCOORD0`, and `COLOR0` outputs, the two matrix constants, and
nine vertex instructions.

## Consequences and boundary

General vertex `COLOR0` input delivery works for the diagnostic layout. This
does not independently clear WorldLit's exact `POSITION/NORMAL/TEXCOORD0/
COLOR0` reflected input layout because the compact diagnostic program omits
the normal input and therefore uses a different reflected color attribute
index. The remaining defect set is the production-specific input layout,
lighting calculation/constants, or stale program/constant state.

A static audit also found that ordinary UI submission loads the UI programs
without invalidating cached world program/fragment state. WP912 does not claim
that this causes the current black triangle; it remains a separate explicit
cache-interleaving check.

The next diagnostic should preserve WorldLit's complete input/output signature
and pass its bound white `vertexColor` to `COLOR0` while avoiding lighting
math. That will separate production layout/reflection from lighting/constants.

This is synthetic RPCS3 implementation evidence. Ordinary single-player
owner-world geometry is not visible, TES3MP remains a separate gate, and
neither mode has displayed in-game geometry on physical PS3. No WP912 hardware
package or request is created; frozen WP891 v1.71 remains the only pending
physical target, and CECHA/B remains deferred.
