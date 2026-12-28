# WP-565 owned-GOTY runtime-bootstrap evidence

WP-555 through WP-565 advance the no-assets OpenMW runtime into externally
mounted, user-owned Morrowind GOTY content. No commercial master, archive, or
loose game asset is stored in Git or copied into the engine update.

## Implemented boundaries

- `wp555-little-endian-morrowind-bsa.patch` makes classic BSA disk integers
  explicitly little-endian for reads, writes, detection, and test fixtures.
- `wp560-contextless-gl-capability-fallbacks.patch` makes optional GL features
  unavailable when the native RSX path has no OSG GL context.
- `wp565-ps3-recursive-vfs-index.patch` recursively indexes packaged resource
  directories with LV2 filesystem APIs on PSL1GHT while preserving the desktop
  iterator.

All three overlays apply in reverse-check mode against the cumulatively patched
OpenMW 0.51.0 source, showing that the recorded patches match the tested tree.
The production checkpoint was then rebuilt with pre-game automation disabled:
its PowerPC64 ELF has a 51,504-byte `.got`, 349 free runtime resource files, and
SHA-256 `642734aba613140f526ff4b39b7e0ce3646455de3f734296a02b9fb66876a418`.

## Emulator observation

The retained RPCS3 0.0.42 `Interpreter (static)` capture used EBOOT SHA-256
`b617bc14965766094b69304b792cf789e7146a38fb88f8dc7dda26920b5b48b1`.
The runner honored the decoder request, observed the complete game shell and
native markers at 1280x720, passed its strict shell and runtime-bootstrap gates,
and found no hard startup error, emulator fault, or `CELL_ENOMEM`. The guest was
still running when the 26.267-second bounded capture ended.

The TTY records:

- `Morrowind.bsa`, `Tribunal.bsa`, and `Bloodmoon.bsa` added successfully;
- packaged `resources/vfs`, `resources/vfs-mw`, and the owned data directory;
- Lua 5.4.8 and all three packaged OpenMW font definitions;
- no prior unknown-archive, missing-GL-context, or missing-MyGUI-core fatal.

The RPCS3 filesystem log additionally records successful opens of
`resources/vfs/mygui/core.xml`, skin resources, font definitions, and their TTF
files. The retained result also proves that the emulator configuration hash did
not change.

## Pause boundary

UI construction next emits repeated `Error loading textures/...dds: code 1`
messages. Their cause is not established. Resume by extending the bounded
post-marker observation window and localizing whether failure occurs in BSA
constrained reads, DDS decoding, or texture byte-order handling. This checkpoint
does not claim a first in-game frame, gameplay, or real-hardware validation.

Evidence is retained under
`reports/runtime/wp565-owned-goty-smoke-rpcs3-0042-interpreter-v5`.
