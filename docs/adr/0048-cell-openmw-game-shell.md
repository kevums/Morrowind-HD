# ADR 0048: link and package the Cell OpenMW game shell before native-world activation

## Status

Accepted for WP-470.

## Context

WP-465 completed the selected OpenMW 0.51.0 component archive and proved the
native MyGUI packet backend in RPCS3, but it did not link the actual OpenMW
application. Linking the full application exposed finite Cell constraints that
component-only builds cannot reveal: the 64 KiB TOC reach, static archive
ordering, PSL1GHT's lack of a separate `libdl`, newlib filesystem gaps, flat
OpenAL include names, and desktop OpenGL symbols retained by OSG/OpenMW code.

RPCS3 also cannot currently complete this executable's process-loader path. A
warm run reaches its HLE
`_sys_prx_register_module("_sysProcessElf")` TODO in about 23 seconds and then
makes no further guest call. This happens before the OpenMW `main` marker and
is not evidence of a guest crash or a real-PS3 incompatibility.

## Decision

- Build `openmw-lib`, `components`, the OpenMW executable sources, OpenAL Soft,
  ICU C++, and FFmpeg PPU objects with `-mminimal-toc`.
- Use GNU archive rescan groups for the cyclic static SQLite/VFS link and an
  explicit static FFmpeg order.
- Supply bounded PSL1GHT filesystem and OpenAL include compatibility surfaces.
- Resolve the legacy OpenGL state/query symbol set, but reject unlowered draw,
  upload, copy, and readback commands unless a native RSX sink is installed.
- Enter the PS3-only game-shell bootstrap before OpenMW logging/configuration,
  reset the compatibility boundary, emit a TTY marker, and write the same
  proof to `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`.
- Package the complete executable as a two-file rolling update with only
  `PARAM.SFO` and `USRDIR/EBOOT.BIN` in the install payload.
- Treat RPCS3 SELF acceptance and OpenMW `main` entry as separate gates. WP-470
  passes the first and remains blocked at the emulator loader for the second.

## Consequences

The complete selected OpenMW game target now compiles, links, strips, encrypts,
and packages for Cell. Unsupported renderer traffic fails visibly instead of
silently drawing incorrect output. A real PS3 can prove entry without a
debugger by deleting the marker file, launching the package, and checking that
the file is recreated.

This decision does not claim a live OpenMW UI frame, game-data loading,
gameplay, final memory fit, performance targets, stereo, Move tracking, or
physical-console execution. The next implementation boundary is a native RSX
command sink installed before OSG begins issuing graphics work.
