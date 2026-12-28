# ADR 0053: run the native profile transaction before OpenMW startup

## Status

Accepted for WP-495.

## Context

WP-350 proved the fixed native control-profile page, DS3 menu navigation,
Eye/GEM preview, and exact 16-byte `INPUTCFG` savedata transaction in a
standalone title. The subsequently linked OpenMW executable still called its
RSX bootstrap directly. Consequently, the production title never displayed
the required gamepad-first selector and no exact selected configuration was
available to later gameplay adapters.

The pre-game page and OpenMW renderer both own the display while active. They
cannot initialize RSX concurrently, and a successful save must remain the
single publication boundary. Reconstructing the configuration later from the
saved record would introduce a second source of truth.

## Decision

- Move the PS3 display, pad, savedata, Move-preview, retry, rendering, and
  confirm loop into `runNativePreGame`. The standalone probe and production
  OpenMW shell call this same implementation.
- A missing or corrupt record visibly restores the DS3 default. Native load or
  display failures fail startup; a failed save returns the menu to editing and
  never publishes a gameplay configuration.
- A successful confirm requires an exact 16-byte save and a rendered final
  confirmation frame. The runtime then stops Move preview, unregisters its
  system callback, shuts down pad ownership, releases both display buffers and
  RSX, and only then returns to the game shell.
- Publish the returned `InputConfiguration` once through a process-local,
  generation-counted value binding. Invalid or second publications fail
  closed. Renderer initialization failure and normal shutdown clear it.
- Run this transaction at the beginning of `GameShell::begin`, before the
  OpenMW RSX device is initialized. Add the exact frontend/input translation
  units and camera, GEM, SPURS, and sysmodule libraries to the Cell OpenMW
  executable.
- Keep the immutable binding as an integration seam. WP-495 does not claim
  that OpenMW's current `MWInput::InputManager` consumes Move poses or motion
  actions yet.

## Consequences

The production executable now contains one ordered boot path: native profile
selection and exact persistence, immutable process publication, RSX ownership
transfer, then ordinary OpenMW startup. The schema-2 packaged probe exercises
that shared path under RPCS3 and requires `openmw_runtime_bound=1` plus binding
generation one.

The complete v0.67 SELF links and packages but still reaches RPCS3's known
`_sysProcessElf` limitation before OpenMW `main`; therefore RPCS3 cannot show
the production menu inside the complete shell. Physical DS3/Move usability,
gameplay input consumption, and simultaneous Move/frame-packed performance
remain later gates.
