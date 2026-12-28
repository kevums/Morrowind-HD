# ADR 0086: Paired session-mode visible-world diagnostics

## Decision

Single-player and TES3MP start-to-visible-world are separate acceptance gates,
but they must be tested over the same OpenMW engine, RSX, input, display, and
content implementation. Diagnostic pre-game automation therefore selects only
the session layer from a startup sentinel:

- `/app_home/openmw/wp894-single-player.enabled` selects single-player.
- An absent sentinel preserves the existing TES3MP automation used by WP-891.
- Presentation-filter OFF, DualShock 3, 720p60, generated content, and the
  diagnostic EBOOT remain identical between the two runs.

The sentinel is read only in builds compiled with
`OPENMW_PS3_PREGAME_AUTOMATION`. It is not a production session-selection
mechanism. User-driven builds continue to use the saved pre-game selection.

The strict RPCS3 gate has mode-specific session readiness. TES3MP requires the
stock-server startup response. Single-player requires the committed native
pre-game handoff with `session_mode=0`, an explicit skipped-network result, and
no TES3MP config or packet trace. Both modes must then satisfy the same engine,
cell-activation, native-world, geometry-upload, and ordered-presentation gates.

## Evidence boundary

WP-894 uses one byte-identical EBOOT for both modes. Static-interpreter RPCS3
runs pass the generated-world boundary in single-player and TES3MP. This proves
that the two session branches can independently reach the shared renderer path
in the emulator. It does not prove ordinary play, user-owned GOTY gameplay,
remote-player rendering, input usability, performance, or physical output.

No WP-894 hardware package exists. Kevin has never seen in-game geometry on a
physical PS3 in either mode. WP-891 v1.71 remains the frozen physical target,
and its result remains pending.
