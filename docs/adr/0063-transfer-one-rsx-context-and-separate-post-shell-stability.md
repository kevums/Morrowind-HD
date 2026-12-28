# ADR 0063: transfer one RSX context and separate post-shell stability

## Status

Accepted for WP-545.

## Context

WP-540 reached renderer handoff but attempted a second `rsxInit` after the
pre-game display had already acquired the process RSX allocation. Both pinned
RPCS3 versions rejected the second `0xf900000` allocation with `CELL_ENOMEM`.
The legacy entry marker was written before native renderer readiness and was
therefore a false-positive success signal.

## Decision

- Represent RSX ownership with a typed `RsxContextHandle` containing the live
  context, host arena, and their sizes.
- Allocate the renderer's 1 MiB command buffer and 32 MiB host arena in the
  pre-game display, release its frame buffers, and transfer the still-live
  context on a Ready result.
- Let `RsxRenderDevice` adopt that handle and skip `rsxInit`; preserve its
  self-initializing path for standalone probes.
- Write the entry marker only after native device, sink, native marker, frame
  lifecycle, and frame marker readiness.
- Publish schema 5 with an explicit `rsx_context_handoff` field.
- Treat complete shell readiness and post-shell stability as separate gates.
  A fatal line after schema 5 fails the strict gate without erasing the proven
  readiness boundary.

## Results

The exact v0.78 EBOOT makes one RSX memory allocation and reaches every
schema-5 readiness field with a 1280x720 surface on RPCS3 0.0.30 and 0.0.42.
The second allocation and `CELL_ENOMEM` are gone. Both runs then expose a
cross-TOC Newlib malloc-lock fault roughly a quarter second after shell
readiness, so post-shell stability remains false.

## Consequences

The process now has one explicit RSX lifetime from pre-game through the game
renderer, and the entry marker again has a strict meaning. The next runtime
work is isolated from RSX ownership: cross-TOC calls into Newlib/libstdc++ must
be made reliable before gameplay can be claimed.
