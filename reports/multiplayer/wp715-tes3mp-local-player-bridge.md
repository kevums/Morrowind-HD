# WP-715 TES3MP local-player gameplay bridge

WP-715 connects the retained TES3MP session to OpenMW's live local-player
state. The game shell binds the bridge only after the pre-game TES3MP
selection and startup handshake succeed, and unbinds it before session
shutdown or a renderer-start failure.

While the game is running, `OMW::Engine::frame` publishes the player's actual
world transform. `MWMechanics::CharacterController` publishes movement and
rotation direction immediately before OpenMW consumes that frame's movement
settings, matching the boundary used by TES3MP 0.8.1. The bridge combines
those two inputs, sends changed state no faster than once per 15 ms, and polls
at most 32 incoming packets per frame. The game-facing structures now expose a
plain 64-bit GUID rather than a CrabNet type.

The focused Cell probe uses the same bridge instead of calling the session's
position methods directly. It passed in pinned RPCS3
`0.0.42-19745-2dc6cf01`: the guest reported
`baseinfo=1 position_sent=1 remote=1 remote_guid=1 state=1 bridge=1`, and the
independent Windows peer confirmed the standard base-info packet, local
position payload, sender GUID, every transform field, and remote response.
The durable evidence is in
`reports/runtime/wp715-rpcs3-20260821-031432`.

The cumulative GCC 13 Cell OpenMW target also compiles and links with both
engine call sites present in the final ELF. It has 53,565,639 text bytes,
2,709,146 data bytes, 1,640,344 BSS bytes, and a 52,536-byte `.got`, below the
64 KiB single-TOC limit. The overlay reverses cleanly from the cumulative
OpenMW source.

This checkpoint proves the local OpenMW-to-TES3MP position path and the
bidirectional bridge transport on Cell. Remote position state is currently
retained as the latest bounded bridge sample; it is not yet mapped to an
OpenMW remote-player actor. The cumulative full game still does not reach
application entry in RPCS3, so physical-PS3 gameplay and networking remain a
required later test. Cell changes and other actor/object/world-state packet
families also remain future work.
