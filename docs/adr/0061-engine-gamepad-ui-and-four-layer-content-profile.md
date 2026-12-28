# ADR 0061: provide gamepad UI in the engine, not the content lock

## Status

Accepted for WP-630. This supersedes ADR 0057 only where it classified Modern
Gamepad UI as a fifth user-supplied mod layer.

## Context

OpenMW 0.51 already implements its optional gamepad-tailored interface. The
exact pinned source has controller-menu settings, focused controller windows,
controller button overlays, gamepad cursor handling, controller tooltips, and
the `GamepadControls` Lua interface. The free runtime resources also contain
the controller layouts and button textures. Requiring an unrelated extracted
“Modern Gamepad UI” source duplicates an engine capability and blocks the
owner-content lock on a component that should not be content at all.

The upstream setting defaults to `controller menus = false` because desktop
OpenMW supports both interaction styles. On PS3, DualShock 3 is the primary
profile and the requested product requires the modern gamepad interface to be
baked in while retaining standard OpenMW UI assets.

## Decision

- Apply `wp630-ps3-controller-menus-default.patch` only to the PS3 OpenMW build.
  It changes the packed default to `controller menus = true`; the normal user
  settings layer can still override it.
- Keep OpenMW's controller UI code and free resources as the implementation.
  Do not add a third-party UI archive to the owner-content package.
- Supersede the content-only v1 profile with
  `config/content-profile-v2.json`. Its external layers are Patch for Purists,
  Morrowind Optimization Patch, Project Atlas, and Expansion Delay.
- Treat catalog versions as acquisition candidates, never as content locks.
  A release stage still requires user-supplied extracted trees, reviewed
  plugin/asset layout, and exact SHA-256 identities.

## Consequences

The regenerated Cell `defaults.bin` decodes to `controller menus = true` and
contains no third-party assets. This regenerated default is queued for the
next engine package after the WP-625 physical handoff checkpoint; the already
published v1.17 diagnostic is intentionally unchanged.

The local v2 audit retains the exact GOTY identity—7,212 files, 967,009,633
bytes, tree SHA-256
`50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a`—and
now correctly reports four missing external components. No mod archive or
payload was downloaded, committed, or guessed into a release stage.
