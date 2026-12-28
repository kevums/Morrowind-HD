# WP-615 persistent presentation filters and safe RSX handoff

## Result

WP-615 adds an optional `OFF` / `SCANLINES` / `CRT` row to the native
pre-game page and addresses a real-hardware hazard at the pre-game to
engine boundary. The production v1.16 update has no diagnostic navigation.
Its content-backed physical-console check has now run and still returned to
XMB inside the renderer handoff, so the correction is not sufficient on the
tested hardware.

The prior v1.15 package launched on a real PS3 and rendered the native pre-game
page, but selecting `START GAME` returned to XMB before the player-name field.
The installed package had no Bethesda content or content-selection layer, so
that return is not proof of a crash and does not localize a renderer failure.
An independent audit found that the old handoff freed both pre-game frame
buffers while GCM still had them registered for scanout. WP-615 transfers those
live allocations together with the one process-lifetime RSX context. The
renderer reuses them at matching dimensions; if replacement is required, it
releases them only after both GCM display slots point at replacement buffers.
RPCS3 reports `reused_pregame_buffers=1` on the normal 1280x720 handoff. This is
a concrete correction, but the new physical evidence proves that another
handoff failure remains.

## Filter contract

The selection remains in the existing 16-byte, CRC-protected version-1
pre-game record. Bits 4-5 of byte 11 were previously unused, so an old valid
record naturally decodes as `OFF` without migration.

- `OFF` returns before any filter RSX state call. It allocates no filter
  geometry and submits zero filter draws and zero intermediate copies.
- `SCANLINES` and `CRT` use translucent geometry over the final surface and the
  existing solid shader. They do not sample or copy the rendered scene.
- Mono presentation uses one scissored pass and one draw. Frame-packed 720p
  uses exactly two passes: 1280x720 at y=0 and y=750. Neither scissor intersects
  the 30-row HDMI blanking interval at y=720..749.
- Maximum modeled attenuation is 0.08 for scanlines and 0.23 for CRT. The
  world and fixed UI keep their native coordinates and layout.

## Verification

The host suite passes 18/18 CTest cases, including filter policy, pre-game
navigation, persistence, legacy-record compatibility, and frame-packed gap
isolation. The complete renderer evidence suite passes 159/159 Python tests.
The locked GCC 13.2 toolchain links the pre-game probe, RSX probe, RSX runtime,
and complete OpenMW ELF. The production ELF has a 51,520-byte `.got`, leaving
14,016 bytes under the single-TOC limit.

Diagnostic RPCS3 evidence is in
`reports/runtime/wp615-owned-goty-rpcs3-0042-interpreter-crt-v3-staging-diagnostic`.
The pinned 0.0.42 static PPU interpreter ran the owned GOTY content for 112.871
seconds with zero fatal lines. It observed schema-5 handoff, reused pre-game
buffers, a 1280x720 CRT pass, one draw, zero copies, no scene sampling, fixed
UI preservation, and an unchanged emulator configuration. The external owned
runtime and its pre-existing stale input sidecar were restored afterward.

Production v1.16 contains 351 free runtime files and no Bethesda or third-party
content. Its finalized package is 20,737,168 bytes with SHA-256
`469e7bb8a114b90d8ea67c945983d8f70132ab364318a596fbd6dc366bd21374`.

## Real-PS3 acceptance check: result and next diagnostic

Kevin installed v1.16 and the WP-620 owner-only GOTY supplement on a physical
PS3. The returned `openmw.cfg` exactly matches the retained WP-620 config. The
latest WP-530 trace contains sequences 1 through 6: pre-game passed readiness
and entered `GameShell::begin`'s renderer handoff, then the title returned to
XMB before OpenMW engine startup. This is a genuine content-backed handoff
failure, not the earlier no-content ambiguity. Evidence is preserved under
`reports/runtime/wp620-physical-console-content-backed-handoff-20260820`.

The coarse trace cannot identify the exact call. WP-625 v1.17 adds paired,
append-only checkpoints around all handoff operations. Install it over the
existing content-backed title, leave the filter off, attempt `START GAME` once,
and return `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`. The player-name/
XMB-OSK and presentation-filter visual checks resume only after this boundary
is stable.
