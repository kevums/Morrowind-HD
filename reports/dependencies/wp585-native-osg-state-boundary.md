# WP-585 native OSG state-apply boundary evidence

WP-585 closes the legacy desktop-GL state work exposed after owned GOTY content
began loading. It does not claim a first presented game frame.

## Implementation

- WP-570 converts DDS header fields from little endian before OSG validates the
  format. Sustained runs no longer report the earlier DDS `code 1` failures.
- WP-575 converts the ESM3 format probe, arithmetic values, enums, arrays, and
  four-character record identifiers from little endian. `Morrowind.esm` now
  advances beyond `TES3` and `GMST` parsing.
- WP-580 prevents OSG's automatic and incremental compile paths from issuing
  desktop-GL texture uploads on PSL1GHT.
- WP-585 makes `osg::Texture2D::apply` and `osg::Program::apply` no-ops only on
  PSL1GHT. Native world and MyGUI bridges continue to lower CPU images and
  resolve programs through the finite RSX shader pack.
- The legacy compatibility boundary recognizes OSG's standard
  `GL_MAX_3D_TEXTURE_SIZE` (`0x8073`) and `GL_MAX_ARRAY_TEXTURE_LAYERS`
  (`0x88ff`) queries and returns zero, matching the unsupported native feature
  set without leaving a stale GL error.

All five new cumulative overlays pass reverse-apply checks against the exact
modified OpenMW 0.51.0 and OpenSceneGraph 3.6.5 sources. No proprietary game or
mod content is stored in Git or either update package.

## Diagnostic owned-content result

RPCS3 0.0.42 static-interpreter trace
`wp585-owned-goty-smoke-rpcs3-0042-interpreter-v18-program-bypass` used the
external user-owned GOTY runtime and stayed live through the full sustained
window:

- `marker_observed=true`, `fatal_lines=0`, and no guest exit;
- no legacy-GL rejection, OpenGL error, access violation, or fatal line;
- all three BSAs and `Morrowind.esm` loaded;
- all bundled Lua scripts enumerated;
- async physics, navmesh persistence, renderer setup, and interface
  localization initialized.

The v0.96 diagnostic EBOOT SHA-256 is
`010ac4b16a5966bd5104065b4ca872576cdaae053be36fcb98bcd87e85678d0e`.
The finalized diagnostic package SHA-256 is
`64d4a57c066975f2afd2b8db72ab33365bd29be67699fdf22c84362762051b93`.
It contains 351 free runtime files and 353 total payload files.

## Production result

The final configured build restores `OPENMW_PS3_PREGAME_AUTOMATION=OFF`.
`verify-openmw-runtime-wp550.sh` passes with a 51,504-byte `.got`, 349 resource
files, and all selected SQLite, libpng, and FFmpeg archives within the
eight-byte per-object global-TOC policy.

The v0.97 production ELF SHA-256 is
`c839eee5c21beb9b533de9504665e3aabc2a858981ed28d97c9306645ed57a03`.
The production EBOOT SHA-256 is
`e759b93b64881e27ff72fd64e122bc6ef64dfa824bba93fc84d702098010df4f`.
The finalized production package SHA-256 is
`ee408ba306c24f491cf8707cb7601fd2d5816b748f98c83955108e1ff7906e21`.

The 61-second production pre-game trace records the first pre-game frame,
`fatal_lines=0`, and no automated handoff or game-shell marker. This is the
intended user-driven production boundary.

## Remaining boundary

The trace proves sustained owned-content engine initialization beyond the
previous loader and legacy-GL failures. It does not yet prove a presented
in-game frame, interactive gameplay, expansion gameplay, performance targets,
or physical-console compatibility.
