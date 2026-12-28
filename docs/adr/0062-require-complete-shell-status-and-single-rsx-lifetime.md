# ADR 0062: require complete-shell status and one RSX lifetime

## Status

Accepted for WP-540.

## Context

WP-535 proved that the complete OpenMW image enters `main` and the native
pre-game loop. To advance the boundary without physical controller input,
WP-540 compiled a deterministic input sequence into only the complete shell's
pre-game runtime.

The diagnostic reached the legacy marker
`OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1`. That marker is written
after boundary reset but before `RsxRenderDevice::initialize`, so it cannot
prove native RSX or frame-lifecycle readiness. The existing host runner treated
it as success and therefore produced a false-positive exit code.

The completed schema-4 line showed that the native device was not initialized.
Both RPCS3 0.0.30 and 0.0.42 logged one successful `0xf900000` RSX allocation
for `Ps3CpuDisplay`, followed by the same allocation during
`RsxRenderDevice::initialize` failing with `CELL_ENOMEM`. The pre-game shutdown
has no RSX-context release operation.

## Decision

- Keep pre-game automation compile-time, deterministic, and diagnostic-only.
- Treat the six startup stages and legacy marker as progress evidence, never as
  complete-shell success.
- Require schema-4 confirmation of boundary reset, native RSX device, command
  sink, native markers, frame lifecycle, pre-game binding, and a nonzero render
  surface. The runner exits 1 if any field is absent or zero.
- Preserve the legacy marker observation so historical evidence remains
  interpretable, but label it when it is a false positive.
- Use exactly one process-lifetime RSX context. The next implementation must
  share or transfer the pre-game context to the renderer rather than invoking
  `rsxInit` twice.
- Place a future complete-shell marker after the full readiness predicate.

## Results

The exact v0.77 EBOOT recorded all six startup stages and an exact saved
DualShock 3 record on both pinned RPCS3 versions. Both strict runs rejected the
legacy marker, observed `CELL_ENOMEM`, recorded a zero-sized surface, and
exited the guest with status 70. There were no separately classified fatal
lines, and the global emulator configuration was unchanged.

## Consequences

The pre-game path itself is no longer the emulator boundary. Renderer lifetime
ownership is. A second `rsxInit` is prohibited in the complete shell, and no
future report may call the shell live from the WP-470 marker alone. The v0.77
package remains a diagnostic artifact and is not a playable or production
release.
