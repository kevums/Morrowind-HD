# ADR-0075: Persist TES3MP launch mode in the pre-game handoff

- Status: accepted for session integration
- Date: 2026-08-21
- Work package: WP-690

## Context

WP-685 proves the genuine CrabNet/TES3MP startup exchange on Cell, but the
native launch transaction has no way to distinguish a normal game from a
multiplayer launch. Starting networking unconditionally would regress the
gamepad-first single-player path, while an unpersisted menu flag could disagree
with the saved launch configuration after a restart.

The 16-byte pre-game record already has reserved bits. Its v1 format stores the
original input selection, and v2 adds display profile and stereo depth. Both
formats are installed on existing builds and must remain readable.

## Decision

- Add `SessionMode::SinglePlayer` and `SessionMode::Tes3mp`; single-player is
  the default and safe fallback.
- Add a fixed `GAME MODE` row to the native pre-game page.
- Store session mode in bit 1 of record byte 10 and advance the record to v3.
- Decode v1 and v2 records as single-player. Continue validating every reserved
  bit and the record CRC before publishing a selection.
- Carry session mode through `Ps3PreGameRuntimeResult` and the durable native
  pre-game marker so the game shell can gate WP-685 transport startup in the
  next integration slice.
- Do not expose TES3MP-VR yet. Its protocol-10 layouts diverge from standard
  TES3MP and require a separately implemented endpoint profile.

## Consequences

Selecting TES3MP now produces a durable, explicit handoff without changing the
default launch. It does not yet establish a game-shell connection or claim
gameplay synchronization. A later slice must require a valid endpoint and a
successful WP-685 startup session before entering multiplayer gameplay.

## Verification

The host pre-game input and renderer tests cover mode cycling, commit locking,
v1/v2 migration, v3 CRC/reserved-bit rejection, persistence, and the visible
row. A GCC 13 Cell build links. RPCS3 build `0.0.42-19745-2dc6cf01` drives the
native page automatically, selects TES3MP, saves the record, and exports
`session_mode=1` with a valid gameplay handoff.
