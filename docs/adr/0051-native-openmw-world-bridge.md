# ADR 0051: install the bounded native world bridge on OpenMW's scene root

## Status

Accepted for WP-485.

## Context

WP-130 through WP-475 established finite OSG render-leaf extraction, shader
permutation mapping, bounded geometry and texture residency, and a native RSX
world backend. WP-480 then gave the game shell sole ownership of frame begin,
presentation, and flips. Those pieces were linked into the complete executable,
but OpenMW's production scene root still had no draw callback that connected
the live OSG render bin to the native resource sink.

The first complete WP-485 link also crossed Cell's finite TOC reach in cached
MyGUI, Lua, and ICU archives. Their pinned sources and semantic contracts were
already valid; the older cached PPU objects simply predated the repository's
minimal-TOC build policy.

## Decision

- Register a named OSG render-bin prototype with one draw callback and route
  OpenMW's `Scene Root` to that bin during `RenderingManager` construction.
- Treat bridge installation as a startup requirement and remove the prototype
  during `RenderingManager` destruction.
- Resolve the active native backend through a generation-counted process-local
  binding installed and removed by `RsxRenderDevice`.
- Keep one finite shader-permutation cache and one bounded native resource sink
  in the draw callback. Limit geometry and texture residency to 64 MiB each.
- Select the captured-compatibility shader-source mode for native finite lookup
  so PS3 OSG's dormant desktop-GL rewrite defaults do not alter the WP-110
  corpus signatures or pull vertex-dispatch machinery into the Cell link.
- Extract the current world-frame state before lowering the first world draw.
  Allow the RSX backend to replace its initial frame state only before fragment
  variants or constant state have been consumed; reject a later mutation.
- Disable shadow frame-texture resolution in this production bridge until the
  live OpenMW cascade producer has an explicit handoff. Shadow bindings are
  counted as bypassed and the submitted world packet samples zero cascades.
- Rebuild pinned MyGUI 3.4.3, Lua 5.4.8, and ICU 70.1 PPU libraries with
  `-mminimal-toc`, retaining their existing host and Cell semantic gates.
- Keep the complete shell's `--no-toc-sort` policy and automatic multi-TOC
  handling.
- Add a PPU probe check that accepts the extracted frame state before the first
  native world draw and rejects a changed state after constants are consumed.

## Consequences

The complete OpenMW target now contains the production route from its named OSG
scene root through finite leaf extraction and resource lowering to the native
RSX backend. The exact packaged probe proves the new frame-state transition,
the late-update guard, the existing world/UI paths, and GPU readback.

Production shadow sampling remains deliberately disabled; the standalone
shadow-cascade producer is still validated, but connecting it to OpenMW's live
shadow traversal is a separate gate. RPCS3 continues to stop the complete
large SELF at its repeatable `_sysProcessElf` HLE boundary before OpenMW
`main`, so this decision does not claim a live OpenMW gameplay frame or physical
console execution.
