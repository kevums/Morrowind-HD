# ADR-0074: Pin the TES3MP wire contract before forward-porting it

- Status: accepted
- Date: 2026-08-20
- Work package: WP-680

## Context

TES3MP 0.8.1 is a substantial OpenMW 0.47 fork rather than a Lua-only
compatibility layer. Its dedicated server, client integration, shared packet
model, and processors add 555 multiplayer files and 48,073 lines relative to
the imported OpenMW lineage. Replacing the PS3 port's pinned OpenMW 0.51 engine
with that older tree would discard later engine work and invalidate the
existing Cell integration.

TES3MP uses its CrabNet fork for RakNet-compatible UDP reliability. Connection
admission first compares a concatenated TES3MP version, TES3MP protocol, and
full source commit. After content pre-initialization, the server requests an
application handshake containing the client's GUID, player name, and server
password.

The TES3MP-VR 0.8.1 tag still advertises protocol 10 while extending several
packet layouts with VR settings and projectile origin/orientation. The version
number alone therefore cannot negotiate those extensions safely.

## Decision

- Keep OpenMW 0.51.0 commit `f4bec41444214a7903bebd178389ca22ca13f646`
  as the engine baseline.
- Pin TES3MP 0.8.1 commit
  `68954091c54d0596037c4fb54d2812313b7582a1` as the standard multiplayer
  protocol and integration reference.
- Pin TES3MP-VR 0.8.1 commit
  `d017fd1545fbc4d78b91bf88d4a08cd5bf5c1532` as a semantics reference, not
  as the default wire layout.
- Pin TES3MP CrabNet commit
  `19e66190e83f53bcdcbcd6513238ed2e54878a21` as the transport dependency.
- Forward-port bounded protocol, session, and gameplay slices into 0.51. Do
  not import either full 0.47 engine tree.
- Use standard TES3MP 0.8.1 packet layouts by default. VR packet extensions
  require an explicit TES3MP-VR endpoint profile because protocol 10 does not
  distinguish them.
- Mark all distributed PS3 builds as altered versions and preserve applicable
  GPL, TES3MP additional-term, BSD, copyright, and trademark notices.

## Consequences

The first runtime milestone is a real CrabNet connection, TES3MP admission
password, content pre-init exchange, and system handshake against a host
reference peer. Gameplay packet families can then be mapped incrementally onto
the existing OpenMW 0.51 world boundaries without claiming full TES3MP before
those processors are present.

## Verification

Exact commits, trees, licenses, protocol constants, and handshake fields are
locked in `config/reference-lock.json` and
`config/tes3mp-protocol-lock.json`. WP-680 records the source-delta and Cell
compile audit.
