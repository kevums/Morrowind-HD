# ADR 0060: distinguish loader, application, and game-shell startup stages

## Status

Accepted for WP-530.

## Context

WP-520 established that RPCS3's `_sysProcessElf` registration is a loader
boundary, not OpenMW application entry. WP-525 reduced the complete PPU image,
but neither RPCS3 0.0.30 nor 0.0.42 emitted
`OPENMW_PS3_GAME_SHELL_BEGIN`.

That marker was too late to localize the stop. The PS3 `main` calls
`GameShell::begin`, which deliberately runs the controller-driven native
pre-game loop before writing the marker. A headless emulator that reached
`main` and waited in pre-game would therefore look identical to an emulator
that never called `main`.

## Decision

- Record a separate diagnostic stage at the first PS3 statement in OpenMW
  `main` and around each material game-shell transition.
- Append compact numeric records to
  `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt` and mirror each record to
  stdout. Decode names on the host instead of carrying six stage-name strings
  in the Cell image.
- Preserve `OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1` as the only
  production success gate. A partial diagnostic trace is never success.
- Remove the stale diagnostic trace before every controlled run, capture it
  afterward, and preserve the underlying runner's exit code.

The ordered stages are `main_entered`, `game_shell_begin`, `pregame_enter`,
`pregame_return`, `pregame_ready`, and `renderer_handoff`.

## Results

The deterministic v0.74 debug ELF is 979,017,880 bytes with SHA-256
`9284480dddf3d4261f796580ff51f76578693bc4bc15903e4730775a40539b36`.
The diagnostic costs 480 bytes of loadable text and 24 bytes of data over
v0.73. Its finalized two-file package is 18,337,264 bytes with SHA-256
`dc1b574bdcf5f7665e719217b4c67b6edda9225f9ce217638936987a95ca6799`.

The exact EBOOT reached `_sysProcessElf` at 8.529622 seconds in RPCS3 0.0.30
and 7.581142 seconds in RPCS3 0.0.42 under static PPU interpretation. Both
strict 180-second runs timed out without fatal lines, any startup-stage record,
or the production success marker.

## Consequences

RPCS3 still proves SELF acceptance and the pre-application loader boundary,
but OpenMW `main` remains unobserved. The result does not prove that `main`
cannot execute: file and stdout absence are negative observations, not an
execution proof. The v0.74 physical-console procedure can now distinguish
pre-`main`, pre-game wait, pre-game return, and renderer handoff. Emulator work
must stay focused on the pre-main runtime/loader path until the first stage is
observed; pre-game automation would not address the current boundary.
