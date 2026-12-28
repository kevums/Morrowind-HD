# ADR 0305: Use the installed title root on physical PS3

## Status

Accepted for the WP1143 implementation and the WP1144 v1.86 hardware gate.

## Context

The WP1142 v1.85 hardware update initialized RSX, completed the video transition,
entered SDL and OpenMW option parsing, then returned to XMB. Its durable exception
trace reported that `defaults.bin` was not found. The file was present in the
installed package at `USRDIR/openmw/defaults.bin`, but the runtime was compiled to
read it through `/app_home/openmw/defaults.bin`.

RPCS3's direct-EBOOT launch made `/app_home` appear valid, so that emulator route
could not prove the filesystem contract used by an installed NPDRM title. The
failure therefore exposed a development-launch assumption, not an RSX or SDL
initialization failure.

## Decision

Use `/dev_hdd0/game/OMWP00010/USRDIR` as the unconditional runtime root for this
fixed-title private build. Apply the same root to OpenMW, the PS3 platform layer,
the native RSX runtime, and the PSL1GHT SDL controller sentinel. Package
`openmw.cfg` with the same root.

Write an early durable trace to
`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`. The trace records
readability and byte counts for `defaults.bin`, `openmw.cfg`, the resource version,
and the owner's installed `Morrowind.esm` before OpenMW option parsing.

Verify the binary in RPCS3 by mounting the stage at the emulator's installed-title
path rather than launching a free-standing EBOOT. Reject a build containing any
remaining `/app_home` string. Keep TES3MP out of this image so the open hardware
gate tests base single-player first.

## Evidence

`reports/runtime/wp1143-installed-title-runtime-root-rpcs3-0002` accepted the
installed-title layout. All four runtime files were readable at their expected
sizes, `Morrowind.esm` loaded, the OpenMW engine loop remained alive through the
observation window, the renderer handoff completed, and zero fatal lines were
reported.

This is implementation evidence only. It does not prove that v1.86 reaches the
menu or world on a physical PS3; that remains the WP1144 hardware gate.

## Consequences

Installed and emulator test layouts now use the same filesystem contract. Direct
EBOOT launches that provide only `/app_home` are no longer supported by this
hardware-target image. The title ID remains fixed as `OMWP00010`; changing it
requires revisiting the root rather than silently falling back.
