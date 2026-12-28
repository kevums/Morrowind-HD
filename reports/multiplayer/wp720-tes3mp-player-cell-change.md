# WP-720 TES3MP player-cell-change runtime

WP-720 implements the standard TES3MP 0.8.1 `ID_PLAYER_CELL_CHANGE`
wire/runtime path. Its payload is the player header, compressed 12-byte
`ESM::Cell::DATAstruct`, compressed cell name, compressed three-float prior
position, the region-change flag, and a compressed region name only when that
flag is set.

The serializer applies Cell-only member reversal to both compressed aggregate
types. This compensates for CrabNet's whole-aggregate reversal on
little-endian peers and gives the big-endian PPU the same bytes. The retained
session now sends cell changes and polls position and cell events without one
packet family discarding the other.

The gameplay bridge detects actual OpenMW cell changes. It retains the prior
sent position, forces the current position packet ahead of a pending cell
change, tracks region changes, retries failed sends, and buffers the latest
remote cell event. `OMW::Engine::frame` publishes the live cell after the world
update, using the raw ESM3 cell flags plus grid, cell-name, and region data.

The focused bridge probe passed with native Windows peers and in pinned RPCS3
`0.0.42-19745-2dc6cf01`. The Cell guest reported
`cell_sent=1 remote_cell=1 remote_cell_guid=1 cell_state=1 bridge=1`. The
independent Windows peer confirmed the Cell packet's GUID, flags, signed grid
coordinates, strings, prior-position floats, and region flag, then returned a
different standard cell change that the guest matched. Durable evidence is in
`reports/runtime/wp720-rpcs3-20260821-033123`.

The cumulative GCC 13 OpenMW target compiles and links with the engine cell
publisher and cell codec symbols present. It has 53,578,023 text bytes,
2,709,714 data bytes, 1,640,408 BSS bytes, and a 52,544-byte `.got`, below the
64 KiB single-TOC limit.

This checkpoint does not create or move remote actors. The bridge has remote
position and cell ownership data, but still needs remote base-info event
retention and an engine-side remote-player registry before actor creation is
safe. The cumulative full game also retains its known RPCS3 pre-application
entry limitation; physical-PS3 gameplay and networking remain required later.
