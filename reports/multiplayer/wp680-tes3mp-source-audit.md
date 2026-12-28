# WP-680 TES3MP 0.8.1 source and forward-port audit

WP-680 pins the official standard and VR TES3MP 0.8.1 tags plus the CrabNet
fork they use. The standard tag is commit
`68954091c54d0596037c4fb54d2812313b7582a1`; the VR tag is
`d017fd1545fbc4d78b91bf88d4a08cd5bf5c1532`; CrabNet is
`19e66190e83f53bcdcbcd6513238ed2e54878a21`.

TES3MP's last imported OpenMW 0.47 lineage is
`f327288953d5cc1281d12b913bfe877359a68f7e`. Diffing that lineage against the
0.8.1 tag produces 817 changed files and 71,146 inserted lines. The dedicated
multiplayer areas alone contain 555 files and 48,073 inserted lines:
235 shared protocol files, 154 client-integration files, and 166 server files.
This confirms that a complete implementation requires the actual client,
packet, and gameplay processors; conceptual Lua compatibility is not TES3MP.

The compatible startup sequence is now fixed: CrabNet protocol 7 transports a
TES3MP protocol-10 connection whose admission password is
`0.8.11068954091c54d0596037c4fb54d2812313b7582a1`. The client then sends
`ID_GAME_PREINIT`; after an accepted response the server requests
`ID_SYSTEM_HANDSHAKE`; the client answers on the reliable ordered system
channel with GUID, compressed name, and compressed server password.

An unmodified core-only CrabNet source build was compiled with the pinned GCC
13 Cell compiler. Bitstream, congestion control, reliability, peer, and utility
sources compile. The only platform boundary is the Linux socket façade:
PSL1GHT needs its SDK include root, `SO_NBIO`, `netClose` with the socket mask,
`sin_len`, and a replacement for Linux interface enumeration. With those
bounded changes, all 57 selected core objects link into a Cell static archive.
No plugin sources are needed by the TES3MP client.

TES3MP-VR adds VR settings and projectile origin/orientation to several packet
families but retains protocol number 10. The PS3 port will therefore default to
the standard 0.8.1 layout and enable those extensions only for an explicitly
selected TES3MP-VR endpoint profile.

This is source, license, protocol, and compile evidence—not yet an RPCS3
connection result or a full gameplay-sync claim.
