# ADR 0050: give the game shell sole ownership of native frame presentation

## Status

Accepted for WP-480.

## Context

WP-475 installed a bounded OpenGL-to-RSX command sink, but deliberately left
presentation separate. The PSL1GHT SDL video driver also initialized RSX,
configured the display, and supplied its own hardware renderer. Linking that
driver unchanged beside `RsxRenderDevice` would create two command-buffer and
video owners. It would also make an SDL swap capable of hiding an extra flip,
which is incompatible with deterministic mono and frame-packed stereo timing.

OpenMW's SDL/OSG bridge normally requires an `SDL_WINDOW_OPENGL` window and a
desktop GL context. The native PS3 renderer has neither. OSG still needs stable
surface traits and a graphics-window lifecycle, while SDL remains useful for
window metadata, system events, controller linkage, and the separately gated
audio surface.

## Decision

- Make `RsxRenderDevice` the sole owner of RSX initialization, video
  configuration, command-buffer submission, double buffering, and flips.
- Build the pinned PSL1GHT SDL 2.31.0 source with an external-RSX overlay. Keep
  the PS3 video metadata, event, joystick, and audio link surfaces, but omit its
  hardware renderer and all calls that initialize RSX, configure video, set
  display buffers, or submit/wait for flips.
- Reject the SDL archive if its undefined-symbol table contains an RSX/video
  ownership function.
- Compile the pinned PPU Recast/Detour libraries with `-mminimal-toc`; the
  additional SDL platform surface moves their default TOC references beyond
  the signed 16-bit reach during the complete game-shell link.
- Link the complete game shell with `--no-toc-sort`. Automatic multi-TOC
  handling stays enabled, while the default TOC reorder no longer moves the
  prebuilt toolchain `libstdc++` descriptors outside signed 16-bit reach.
- Add a process-local `NativeFrameLifecycle` binding that exposes the native
  surface plus idempotent `beginFrame` and single-owner `presentFrame` calls.
- Create OpenMW's SDL window without `SDL_WINDOW_OPENGL`; set its dimensions
  and OSG traits from the installed native 1280x720 frame surface; create no GL
  context; and skip desktop GL identification, extension, and format-selection
  realize operations.
- Begin a native frame when OSG realizes or makes the context current. Treat a
  duplicate begin as an idempotent success.
- Map one OSG/SDL swap to one native `presentFrame`, then begin the next frame.
  Keep legacy `glFlush` and `glFinish` as command submission/idle operations;
  neither may present.
- Publish a hardware-observable readiness marker at
  `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt` only after the native
  lifecycle is installed and its surface is valid.
- Prove the lifecycle through the packaged PPU UI probe by checking one begun
  frame, one idempotent duplicate begin, exactly one render-index transition,
  one rejected inactive present, and GPU readback of the submitted UI packet.

## Consequences

The native device now has an explicit, auditable presentation boundary, and
SDL cannot compete for RSX or video ownership. The same lifecycle and patched
SDL archive link into the complete OpenMW target. The standalone RPCS3 probe
proves the lifecycle, one-flip invariant, native UI submission, and readback.

SDL input and audio are retained only as compiled linkage surfaces here; this
decision does not replace their separate runtime gates. RPCS3 still reaches
its repeatable large-SELF `_sysProcessElf` loader limitation before OpenMW
`main`, so this work does not claim that the complete game shell presented a
live frame. OSG world-draw/resource lowering, game-data loading, target frame
rates, frame-packed stereo, Move tracking, and physical-console execution all
remain open.
