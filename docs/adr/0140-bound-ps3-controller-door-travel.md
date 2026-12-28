# ADR 0140: Bound PS3 controller-driven exterior travel

## Status

Accepted on 2026-08-24 for WP-961.

## Context

WP-960 proved expansion save/reload compatibility with a diagnostic console
transition. It did not prove that an ordinary OpenMW activation action could
leave the shipwreck cabin. The cabin starts with the real
`in_de_ship_cabindoor` teleport door in focus, so it provides a deterministic
input-driven gate without moving the player, invoking the console, or calling
`ActionTeleport` directly.

The first controller run exposed an instrumentation bug: an exterior-cell
`RefId` was incorrectly converted to an interior string before the A press.
Once corrected, OpenMW received the normal SDL controller button and began its
ordinary 3x3 exterior activation. The destination cell and one neighbor loaded,
then main-memory allocation failed while a second neighbor was inserted.

A single active destination cell completed travel and continued to present,
but two optional consumers remained above the physical memory envelope. The
background exterior preloader could still warm neighboring cells, and Azura's
Coast region ambience later tried to allocate several WAV buffers with only a
few MiB free. The first post-transition framebuffer diagnostic also needed to
reuse its already allocated 1 MiB transfer page instead of allocating a second
page at the low-memory boundary.

## Decision

On PS3, use a one-cell exterior active window. The window follows OpenMW's
ordinary cell-grid transition when the player crosses a boundary; desktop
OpenMW retains its existing grid radius. When travel departs an interior,
clear cached resource templates after the old cell is unloaded and before the
new exterior cell competes for memory.

Below a 24 MiB reserve, suppress speculative neighboring exterior preloads and
optional region-ambience selection. Exploration music, native audio output,
voices, gameplay SFX, footsteps, and water-sound paths remain enabled. Retain
the existing 1 MiB native framebuffer transfer page until the sentinel-gated
door-transition readback completes, then release it normally.

The WP-961 diagnostic presses and releases controller A through
`ControllerManager` and `A_Activate`. It requires the focused object to be a
teleport door in `Unknown Shipwreck, Cabin`, accepts only a completed exterior
destination, and writes a readiness marker for a unique post-transition RSX
capture. The automation is compiled but release-off unless its sentinel is
present; the PS3 exterior-memory policies are release-default.

## Consequences

The accepted owner-linked RPCS3 run activates `in_de_ship_cabindoor`, unloads
the cabin, loads only `Azura's Coast Region (16, 4)`, completes controller
release, and presents a later frame with 22 world draws. Its unique 1280x720
framebuffer contains 664,269 nonblack pixels in the world region and passes an
independent verifier. The 300-second observation contains no `CELL_ENOMEM`,
`std::bad_alloc`, fatal line, or neighbor exterior-cell activation. Native
exploration music remains active while low-memory region ambience is omitted.

This proves ordinary single-player controller door travel in the shared OpenMW
implementation under RPCS3. RPCS3 is implementation evidence, not physical PS3
proof. It does not prove physical single-player start-to-visible-world,
physical TES3MP, raw DualShock 3 input, cross-cell exterior walking, ordinary
quest progression, or sustained maximum-load performance.

No WP-961 hardware package is created and no hardware test is requested.
WP-955 remains the pending single-player physical package. TES3MP's physical
start-to-visible-world gate remains separate because it adds its session and
network layer over the same engine, RSX, input, display, and content
implementation. No CECHA/B work is introduced.
