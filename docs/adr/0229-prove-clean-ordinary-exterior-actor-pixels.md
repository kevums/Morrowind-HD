# ADR 0229: Prove clean ordinary exterior-actor pixels

- Status: accepted emulator implementation evidence
- Date: 2026-08-26
- Work package: WP-1050
- Production target behavior changed: no; diagnostic staging and verification only

## Context

WP1049 proved that the clean compact-key image reaches the separate
single-player and TES3MP visible-world gates in RPCS3. Its exterior TES3MP
actor also reached native RSX submission, but submission alone did not prove
that the actor contributed visible framebuffer pixels.

The earlier WP902 A/B proved ordinary actor pixels in the cabin path. The
compact-key repair specifically affects the heavier exterior actor load, so
that older result could not close the repaired path's pixel gate.

## Decision

Reuse the exact WP1049 EBOOT and TES3MP stage. Add only the four existing
opt-in A/B control sentinels that:

- capture an actor-present frame and then suppress only the exact remote actor;
- preserve resolved depth, culling, winding, and alpha state;
- preserve the real source texture and sampler;
- preserve the real material, lighting, fog, and shadow inputs.

Run the stock peer in the exterior-confirmed `(16, 4)` mode and retain the
existing lifecycle, projection, readback, content, and server-preservation
controls.

The legacy verifier expects every changed pixel to fit one small box. Exterior
sky motion adds small changes across the frame, so it correctly rejects these
captures as ambiguous under its old rule. WP1050 does not hide that drift. It
reports the raw whole-frame change separately, then requires RGB delta of at
least 48 for an actor-sized, coherent component. At least 75 percent of all RGB
change energy must be substantial, the component must contain at least 1,000
pixels, and the substantial region must remain bounded away from the horizontal
frame edges.

## Evidence

Two independent static-interpreter RPCS3 runs pass:

- Run 0001: 49,762 substantial pixels in a 244 by 442 box; the largest
  component contains 42,631 pixels and 85.67 percent of the substantial set;
  substantial pixels account for 95.03 percent of total RGB delta.
- Run 0002: 49,764 substantial pixels in a 241 by 444 box; the largest
  component contains 42,932 pixels and 86.27 percent of the substantial set;
  substantial pixels account for 94.49 percent of total RGB delta.

Each present frame plainly contains the ordinarily textured Dunmer actor; the
paired frame suppresses it. Each run loads all GOTY masters, reaches the
exterior, submits 21 initial and 21 updated actor draws, applies animation and
stat updates, disconnects and deletes the actor, preserves the stock server,
and reports no `std::bad_alloc`, deep diagnostic trace, failed actor render, or
fatal line.

## Consequence and boundary

The clean compact-key TES3MP image repeatably produces ordinary exterior actor
pixels in RPCS3. This closes the emulator actor-pixel gate that WP1049 left
open.

The low-level exterior background drift remains explicit and visually correct
cloud/sky output is not certified. A short controlled actor lifecycle is not a
sustained multiplayer session. RPCS3 remains implementation evidence only:
this does not prove single-player or TES3MP start-to-visible-world on physical
PS3, and WP1050 creates no hardware package or hardware-test request.
