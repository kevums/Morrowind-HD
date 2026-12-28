# WP-360 pinned RecastNavigation certificate

Status: Cell PPU static build and RPCS3 semantic contract passed

OpenMW's exact RecastNavigation fork at
`03259f3287ff8330f0d66fcd98d022edddffaa97` was downloaded as a 1,446,030-byte
archive. Its SHA-512 matched the value pinned by OpenMW. Source and build trees
remain below ignored `vendor-cache/` and `build/`; no duplicate third-party
source is added to the rolling baseline.

Release static builds for Linux and Cell PPU produced DebugUtils, Detour,
DetourCrowd, DetourTileCache, and Recast plus the package config consumed by
`find_package(RecastNavigation CONFIG)`. The Cell versions were built by GCC
13.2.0. Their combined archive size is 826,860 bytes; archive bytes are not a
linked runtime footprint estimate.

The host and big-endian PPU executed the same strict fixture:

| Metric | Host | RPCS3 PPU |
|---|---:|---:|
| grid | 20x10 | 20x10 |
| walkable triangles | 4 | 4 |
| Detour navmesh data | 436 bytes | 436 bytes |
| path polygons | 2 | 2 |
| straight-path points | 2 | 2 |
| semantic hash | `2ab46be90a89f12d` | `2ab46be90a89f12d` |

The PPU result ended with `failures=0`; the retained TTY evidence hash is
`ef45e06f8d180e15b238b25d41117021e64d0d4142c46f82095b0322a5e6f801`.
The raw PPU ELF is 1,544,016 bytes with SHA-256
`da1e3267f2e35439bb98973b2f2345a6a370925b80f8b93701d10aae473b0c6e`.

Re-running the unmodified OpenMW target configure with the new package clears
the former Recast blocker and stops next at the unconditional
`find_package(OpenGL REQUIRED)` on `CMakeLists.txt:274`. This is a truthful
renderer-overlay gate: native RSX libraries are not mislabeled as OpenGL.

Reproduce the dependency and probes with `scripts/test-recast-wp360.sh`, make
the RPCS3-ready SELF with `scripts/package-recast-probe.sh`, and collect guest
evidence with `scripts/run-probe-rpcs3.ps1 -ProbeKind recast`.

Not claimed: complete OpenMW configuration, OpenMW navigation linkage,
ArcDash integration through OpenMW navigation, performance, memory budget, or
physical-PS3 execution.
