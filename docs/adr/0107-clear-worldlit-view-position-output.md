# ADR 0107: Clear the WorldLit view-position output

## Context

WP914 proved that exact WorldLit inputs with only `POSITION`, `TEXCOORD0`, and
`COLOR0` produce a frame byte-identical to WP912. WP913's 160 outside-target
pixels therefore come from one or more additional outputs: view position in
`TEXCOORD1`, three shadow coordinates in `TEXCOORD2..4`, or secondary color in
`COLOR1`.

The next split must add exactly the first extra output while retaining the
same four inputs, neutral normal use, fragment program, geometry, texture, and
render target.

## Decision

Add `diagnostic_world_view_position_vertex_color.vcg`. It retains
`POSITION/NORMAL/TEXCOORD0/COLOR0` at production indices and emits
`POSITION`, `TEXCOORD0`, `TEXCOORD1`, and `COLOR0`. `TEXCOORD1` receives the
production-style `mul(modelView, position).xyz` view position. It does not
emit shadow coordinates or `COLOR1`.

RSX initialization fails closed unless all four input indices match WorldLit.
The draw binds the same four `NativeWorldVertex` fields and additionally loads
the model-view constant. The sentinel
`/app_home/openmw/wp915-single-player-world-diagnostic-view-position-color.enabled`
takes precedence over inherited diagnostics. Its marker names the exact output
set so a stale or broader program cannot satisfy the gate.

## Evidence

RPCS3 evidence
`reports/runtime/wp915-owned-goty-single-player-world-diagnostic-view-position-color-rpcs3-0001`
used the static PPU interpreter and exact WP915 EBOOT. The guest completed its
renderer handoff in 351.979 seconds, survived the 300-second grace policy, and
reported zero fatal lines. Seven source draws became seven submitted WP915
diagnostic draws with one triangle upload.

The target remains visible magenta with 28,688 magenta pixels. The WP915
present frame has SHA-256
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical over all 1280x720 pixels to WP914. The three-way
comparison reports zero WP914-to-WP915 differences and zero pixels matching
WP913's 160-pixel side effect. Classification is
`view_position_output_no_side_effect`.

## Consequences and boundary

Production-style view-position output in `TEXCOORD1` is cleared as the cause
of WP913's strips in this diagnostic. The remaining output candidates are
`TEXCOORD2..4` shadow coordinates and `COLOR1`. The next independently
testable split should add only `shadowCoord0 : TEXCOORD2` on top of WP915.

This does not clear WorldLit lighting, shadow sampling, the production fragment
program, UI/world program-cache invalidation, or ordinary owner-world
visibility. This is synthetic RPCS3 implementation evidence only. Neither
single-player nor TES3MP has displayed in-game geometry on physical PS3. No
WP915 hardware package or request is created; frozen WP891 v1.71 remains the
only pending physical target, and CECHA/B remains deferred.
