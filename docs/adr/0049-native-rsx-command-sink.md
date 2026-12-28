# ADR 0049: install a bounded native RSX command sink before OpenMW configuration

## Status

Accepted for WP-475.

## Context

WP-470 linked and packaged the complete selected OpenMW game shell, but its
legacy OpenGL compatibility boundary had no native command consumer. It could
retain desktop state and answer bounded queries, while every draw, upload,
copy, and readback operation failed closed. This was sufficient to prove the
Cell link and package, but not to establish that graphics commands can reach
RSX from the actual OpenMW process.

The OpenMW/OSG stack still issues a small legacy OpenGL state surface before
native world and UI lowering is complete. The first safe translation slice is
viewport, scissor, color/depth/stencil clear, flush, and finish. Frame
presentation must remain a separate owner: treating `glFlush` as a flip would
allow hidden double-presentation once the explicit stereo/presentation policy
is enabled.

Linking the new runtime archive into the complete game shell also exposed a
Cell-wide TOC constraint in OpenSceneGraph. The durable fix is to compile all
selected PPU OSG libraries and plugins with `-mminimal-toc`, rather than depend
on static-library order or selectively rebuild one object.

## Decision

- Define the bounded desktop-GL ABI locally so the native runtime archive does
  not depend on OSG headers.
- Install `LegacyGlRsxCommandSink` only after `RsxRenderDevice` has initialized
  and before OpenMW logging, configuration, or OSG setup begins.
- Convert OpenGL bottom-left viewport/scissor coordinates to RSX top-left
  coordinates and reject rectangles outside the current surface.
- Pack clear color as A8R8G8B8 and depth/stencil as Z24S8, mapping only the
  color, depth, and stencil clear bits supported by this slice.
- Make `glFlush` submit the command buffer and `glFinish` wait for idle; neither
  operation may flip or otherwise own presentation.
- Keep unlowered draws, texture transfers, copies, and readback fail-closed at
  the legacy boundary.
- Prove the adapter with the same PPU runtime archive used by the game shell:
  issue full-surface and scissored clears, read both pixels back, validate
  coordinate conversion and packing, inject invalid commands, and verify no
  flip was submitted.
- Emit an independent hardware marker at
  `/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt` only after both the native RSX
  device and command sink are ready.
- Build the reusable PPU runtime archive with deterministic `ar`/`ranlib`
  headers so repeated rolling-baseline builds do not encode member timestamps.
- Compile all selected PPU OSG components and plugins with `-mminimal-toc`.

## Consequences

The validated compatibility commands now reach native RSX and preserve a
single explicit presentation owner. The standalone PPU probe makes this
contract observable in RPCS3 through GPU readback, not merely symbol or link
inspection. The complete OpenMW game shell uses the same runtime archive and
can expose sink initialization on hardware even if RPCS3 remains blocked in
its large-SELF `_sysProcessElf` loader path before `main`.

This decision does not claim that OSG draw calls, vertex/index data, textures,
or render-target copies have been translated. It also does not claim a live
OpenMW/MyGUI frame, game-data loading, gameplay, final memory fit, target frame
rates, frame-packed stereo, Move tracking, or physical-console execution. The
next renderer gate is a bounded native draw/resource path followed by the first
explicitly presented OpenMW frame.
