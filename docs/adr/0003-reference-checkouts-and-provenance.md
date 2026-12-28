# ADR-0003: Keep VR and Quake II trees read-only and provenance-aware

- Status: accepted
- Date: 2026-08-13
- Work package: WP-000

## Context

OpenMW-VR contains useful tracked-hand, pointer, motion-combat, camera, and
stereo concepts but targets OpenXR/HMD execution. The local Quake II PS3 port
contains valuable native-RSX work and a heavily modified working tree whose
exact provenance and behavior must be audited before reuse.

## Decision

- Pin OpenMW-VR branch `openmw-vr` at
  `0f520f65c3e085369e66d6a90ce871e817d4533f` as a read-only reference and
  exclude it from default builds.
- Pin the public Quake II reconnaissance baseline at
  `387d2ea9edf8e7d5629589bdf47fd27891f5b34e`.
- Keep Kevin's local Quake II checkout external and read-only. WP-015 records
  its HEAD, dirty state, file/line evidence, license, and reusable candidates.
- Copy no code until the donor manifest classifies it as concept-only, adapt,
  attributed copy, or do-not-reuse.

## Consequences

This prevents accidental dependence on OpenXR, Quake-specific rendering, unsafe
dynamic-buffer reuse, or untracked local/proprietary inputs.

## Verification

Reference identities are in `config/reference-lock.json`. Real local paths live
only in ignored `config/reference-paths.json`.

## Revisit trigger

Promote changes only through the reviewed WP-015 handover delta and WP-090
donor manifest.
