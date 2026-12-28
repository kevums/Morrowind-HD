# WP-630 engine-provided gamepad UI and content profile v2

## Result

The Modern Gamepad UI requirement is now assigned to the correct layer. Pinned
OpenMW 0.51 already implements the controller-tailored interface, including
controller-window focus, button overlays, cursor handling, tooltips, and its
Lua control interface. Its free runtime tree contains the corresponding layouts
and button textures. No separate third-party UI content source is required.

The PS3-only overlay changes OpenMW's packed default from
`controller menus = false` to `controller menus = true`. It applies cleanly to
the exact pinned upstream commit and reverses cleanly after application. The
Cell build regenerated a 61,004-byte `defaults.bin` with SHA-256
`1cc71cd590b2fca0cb519cae5f4bd02f607965d335fc5e0c77e3147b7ee91d2e`;
decoding it confirms `controller menus = true`. User settings can still
override that default.

This default is queued for the next engine update after the WP-625 hardware
handoff check. The already-issued v1.17 diagnostic package remains unchanged,
so its identity and focused checkpoint test stay valid.

## Corrected external-content boundary

`content-profile-v2.json` contains the owned GOTY layer and four actual
external layers: Patch for Purists, Morrowind Optimization Patch, Project
Atlas, and Expansion Delay. Modern Gamepad UI is recorded separately as an
engine component.

The refreshed read-only GOTY audit preserves the prior exact identity: 7,212
files, 967,009,633 bytes, six required master/archive files, and tree SHA-256
`50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a`.
It now correctly reports four missing external sources. The release gate stays
closed until Kevin supplies extracted trees and their plugin/asset layouts are
reviewed and hashed.

The acquisition catalog records current candidates—not locks—of Patch for
Purists 5.0.6, Morrowind Optimization Patch 1.18.0, Project Atlas 0.7.5, and
Expansion Delay 1.3. Nothing was downloaded or bundled automatically.

## Verification boundary

The content-tool suite passes 11/11 and the complete renderer/evidence suite
passes 161/161. No external mod payload, source path, or redistribution
artifact is tracked. Physical controller-menu presentation remains unproved
until the renderer handoff is stable and a later package containing this
default reaches the title menu.
