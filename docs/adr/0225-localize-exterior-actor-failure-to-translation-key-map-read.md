# ADR 0225: Localize the exterior actor failure to the translation key-map read

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1046
- Production target behavior changed: no

## Context

WP1045 localized the settled exterior TES3MP remote actor failure to a
`NiKeyframeData::read(NIFStream*)` payload in the base animation file. WP1046
added sentinel-gated checkpoints around rotation, optional XYZ rotation,
translation, and scale operations for the current throwing `xbase_anim`
record. The observer retained the last checkpoint during exception unwinding
without changing key parsing, caches, renderer policy, or memory policy.

The first WP1046 image scoped the observer to record 103. Its added code moved
the memory-pressure failure forward to record 95, so no WP1046 marker fired;
that run is retained as rejected scope evidence. A v2 image changed only the
scope constant to the observed record 95 and retained the same code footprint.

The accepted trace completed rotation-map allocation and reading, skipped the
XYZ branch, then completed translation-map allocation. It emitted
`checkpoint:translations_read_before` followed by
`exception:translations_read_before`. Scale allocation was never reached. The
observer reported 106,496 bytes available at both the final checkpoint and
unwind. These figures are diagnostic-instance observations, not production
limits.

## Decision

Classify the immediate failure boundary as
`Vector3KeyMap::read(nif, false, "translations")` within the current throwing
`NiKeyframeData` record. Rotation-map allocation and parsing, translation-map
object allocation, and all earlier NIF-reader layers are no longer competing
immediate causes for this image.

Do not yet attribute the throw to the key-map header, interpolation value,
key-count read, vector allocation, or individual translation key records.
WP1047 will instrument those ordered boundaries while preserving the inherited
failure and visible-world diagnostics.

## Consequence

The next independently testable gap remains entirely inside emulator/static
evidence. No hardware package or hardware test is requested.

The automated RPCS3 visible-world diagnostic passed, but its frame is not
certified as visually correct and RPCS3 is not physical-PS3 evidence. Exterior
remote-actor native submission remains zero. Sustained TES3MP and the separate
single-player and TES3MP physical start-to-visible-world gates remain open.
