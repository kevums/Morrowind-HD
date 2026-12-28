# ADR-0084: Keep automated world diagnostics filter-off

## Context

The diagnostic-only `OPENMW_PS3_PREGAME_AUTOMATION` sequence originally walked
through SCANLINES and CRT before starting TES3MP. That behavior was useful for
an early menu/renderer integration test, but it silently carried CRT into later
automated world packages. WP-890's initial hardware instructions therefore
described a manual filter-off run while its actual EBOOT automatically selected
CRT.

## Decision

- Automated engine/world diagnostics select TES3MP but retain the default OFF
  presentation filter.
- Filter behavior remains covered by its dedicated probes and explicit manual
  profile selection.
- Hardware automation packages identify themselves as automatic in their XMB
  title and instructions.
- `OPENMW_PS3_PREGAME_AUTOMATION` remains diagnostic-only; production packages
  must build it OFF.

## Consequences

The first physical-world scanout test no longer depends on controller input or
an optional overlay. Its trace can require `presentation_filter=0`. Dedicated
filter tests remain free to select CRT or scanlines without changing the world
diagnostic baseline.
