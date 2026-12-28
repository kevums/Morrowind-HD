# ADR 0030: Pinned Cell RecastNavigation dependency

- Status: accepted
- Date: 2026-08-14
- Work package: WP-360

## Context

The WP-030 minimal OpenMW configure stopped at the first absent target
dependency, `RecastNavigation`. OpenMW 0.51 pins its fork at commit
`03259f3287ff8330f0d66fcd98d022edddffaa97` and expects a CMake config when
`OPENMW_USE_SYSTEM_RECASTNAVIGATION` is enabled. Merely compiling an archive
would not establish that its geometry, endian behavior, allocator use, and
Detour query path execute correctly on Cell PPU.

## Decision

Fetch only the exact OpenMW fork archive and require its recorded SHA-512
before extraction. Keep the archive, extracted source, build trees, and
installed prefixes ignored rather than committing a duplicate vendor tree.
Build Release static forms of DebugUtils, Detour, DetourCrowd,
DetourTileCache, and Recast for both the Linux host and Cell PPU, with demos,
examples, and upstream tests disabled. Preserve the fork's zlib-style
`License.txt` notice for any later source distribution.

Expose a bounded project probe only when
`OPENMW_PS3_BUILD_RECAST_PROBE=ON`. The probe asks Recast for the bounds, grid,
and walkability of a 20 by 10 floor, then asks Detour to create and query a
two-polygon navigation mesh. Hash only logical integer metrics and
millimetre-quantized path positions in a defined little-octet order, so the
host and big-endian PPU results can be compared directly.

Use the mandatory PS3 executable sequence—strip, `sprxlinker`, then NPDRM
SELF—before RPCS3 execution. A raw PSL1GHT ELF is not runtime evidence. Pass
the installed package directory explicitly as `RecastNavigation_DIR`, because
the Cell toolchain intentionally limits package searches to curated target
roots.

Do not satisfy OpenMW's subsequent `find_package(OpenGL)` with RSX libraries
or empty stubs. That gate needs a source overlay that selects the already
accepted native RSX render-device route and removes OpenGL/OSG linkage only
from code that has a real native replacement.

## Consequences

The reproducible build creates all five static PPU archives and a valid
`recastnavigation-config.cmake`. Host CTest and the RPCS3 PPU run agree on a
20x10 grid, four walkable triangles, 436 bytes of Detour navmesh data, a
two-polygon path, two straight-path points, and semantic hash
`2ab46be90a89f12d`. The PPU probe links with GCC 13.2.0 under
warnings-as-errors and exits with zero guest failures.

This certifies the pinned Recast/Detour dependency and bounded algorithms. It
does not certify OpenMW navigation integration, ArcDash gameplay integration,
performance, memory ceilings, or physical-console behavior. No hardware test
is requested for this dependency-only checkpoint.

The next unmodified OpenMW configure blocker is the unconditional OpenGL find
at `CMakeLists.txt:274`. Full `OMW::Engine` startup remains unclaimed.

## Revisit trigger

Re-run the contract if the Recast revision, Cell compiler, build flags,
poly-reference width, query-filter dispatch, or quantization rules change.
Add OpenMW-owned navmesh fixtures once the engine navigation components can
link on the target.
