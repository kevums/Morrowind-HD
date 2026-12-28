# ADR 0134: Use native readability for PS3 default settings

## Context

Kevin tested WP951 v1.81, WP952 v1.82, and WP953 v1.83 on a physical PS3.
All three returned to XMB and none displayed the cabin. The captured parser
trace completed configuration reading and logging, then stopped at
`Settings::Manager::load`. Its exception says `defaults.bin` was not found.

All three raw package inventories contain the expected 61,004-byte file at
`/USRDIR/openmw/defaults.bin`. The same package path is `/app_home/openmw/
defaults.bin` at runtime. The settings manager rejected it solely through
`std::filesystem::exists` before the existing settings parser attempted to
open it.

## Decision

Retain the shared OpenMW settings parser and path selection. On PSL1GHT, record
the metadata result but admit the required default-settings file through a
native `fopen` probe instead. The file is accepted only if that direct open and
close succeed. Record an 11-stage durable trace at
`/dev_hdd0/tmp/openmw_ps3_wp954_defaults_settings_trace.txt`, covering the
selected path, metadata result, native open, byte count, parser completion,
static-value initialization, and final initialized-setting count.

Non-PS3 builds retain the existing `std::filesystem::exists` contract.

## Evidence

The complete Cell OpenMW image linked successfully. Its stripped linked ELF is
56,699,656 bytes with SHA256
`0b4c65dc01b7ea797e2ed5e3cf60f235623d92306477aeafcbb0b0a10cf7b589`.
The exact EBOOT is 18,627,504 bytes with SHA256
`a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2`.

The forced-1080p static-interpreter RPCS3 run at
`reports/runtime/wp954-owned-goty-direct-default-settings-rpcs3-0001` passed.
The trace completed all 11 stages, observed both metadata and native-open
success, read exactly 61,004 bytes, and parsed and initialized 483 settings.
The 30-stage option parser completed without an exception. All three
owner-provided GOTY masters loaded, `Unknown Shipwreck, Cabin` submitted 15
world draws and 341 geometry uploads, and independent 1280x720 framebuffer
readback found 8,734 nonblack pixels, including 2,069 in the world region.

RPCS3 is implementation evidence only, not physical-PS3 proof.

## Consequences

The prior physical failure is no longer reproduced by the exact WP954 image in
RPCS3. The single-player physical start-to-cabin gate remains open until a
later physical package proves the native read on hardware. No package is
created by this decision alone. The separate TES3MP start-to-visible-world
gate remains open and physically untested. CECHA/B remains deferred.
