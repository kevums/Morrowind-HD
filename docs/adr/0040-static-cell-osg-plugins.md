# ADR 0040: Static Cell OSG plugin surface

- Status: accepted
- Date: 2026-08-14
- Work package: WP-430

## Context

WP-425 proved OpenMW's complete OpenSceneGraph 3.6.5 nodekit surface on the
Cell PPU, but a real OpenMW configure still required nine osgDB plugins. A
dynamic plugin directory is a poor fit for the port's static PSL1GHT runtime,
and accepting the desktop list unchanged would add the DAE plugin and its
COLLADA dependency without evidence that legal Morrowind GOTY data needs it.

Plugin selection also has to preserve support for user-owned GOTY data,
Tamriel Rebuilt, and ordinary OpenMW asset/mod workflows without embedding or
extracting copyrighted game content into the repository.

## Decision

Retain and statically register these eight OpenSceneGraph plugins:
`osgdb_bmp`, `osgdb_dds`, `osgdb_freetype`, `osgdb_jpeg`, `osgdb_osg`,
`osgdb_png`, `osgdb_serializers_osg`, and `osgdb_tga`.

Omit `osgdb_dae` and COLLADA discovery only when
`OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT` is enabled. Desktop OpenMW behavior
is unchanged. A read-only TES3 BSA directory-table audit found 6,319 DDS and
12 loose TGA assets in the user's legal GOTY installation, and no DAE assets.
The remaining retained formats cover OpenMW's configured serialization/font
surface and common mod/Tamriel Rebuilt compatibility without requiring DAE's
additional dependency.

Whole-archive link the eight plugin archives so their static registration
objects cannot be garbage-collected. Keep native RSX as the only render
device. The contract must register all eight plugins, round-trip BMP, DDS,
JPEG, PNG, and TGA images in memory, register the FreeType and OSG readers,
round-trip an OSGT node graph, and report zero calls through the finite GL shim.
Host and Cell must share semantic hash `ff072dbe3b808c99`; encoded byte counts
are diagnostic because codec output differs slightly by target ABI.

## Consequences

The clean host and Cell workflow builds all eight static archives and passes
16/16 tests in both Release and ASan/UBSan configurations. The Cell contract
reports 8,028,575 text, 319,000 data, and 284,312 BSS bytes: 8,631,887 bytes
total, below the WP-430 512 KiB BSS and 10 MiB total gates.

Four isolated RPCS3 launches of the final EBOOT complete with zero guest
failures, all eight registrations, five image round-trips, zero GL calls, and
the exact host semantic hash. A fresh real OpenMW Cell configure finds the
complete OSG component and retained plugin surfaces without DAE, then reaches
the next dependency boundary: Boost 1.70 or newer for Cell.

This closes static OSG codec/registration discovery and target-ABI execution.
It does not yet close OpenMW VFS-backed game-asset loading, NIF-to-OSG asset
integration, MyGUI, the complete OpenMW link, final memory, or frame-time
targets.

No physical PS3 run is required for this dependency-semantic gate. Hardware
remains necessary for final memory and scheduling, native RSX frame time,
Move/camera tracking, and frame-packed 3D validation.

## Revisit trigger

Re-run WP-430 if OSG, the plugin list, registration mode, codec dependencies,
compiler, pthread/gthread runtime, GL shim, OpenMW plugin discovery, or the
semantic contract changes. Reopen DAE only if a supported legal asset set or a
required mod proves it necessary and the COLLADA cost is accepted.
