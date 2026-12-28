# WP-030 Cross-Configure Probe

Status: stopped at the expected first missing target dependency

The pinned Cell PPU GCC 13.2 compilers passed CMake ABI and feature detection, and the runtime-only initial cache was
loaded. Sample cache values were confirmed in the generated `CMakeCache.txt`, including runtime on, launcher/tools/
tests off, standard Lua selected, shared libraries off, and static OSG requested.

Configuration then stopped at `find_package(RecastNavigation REQUIRED CONFIG)` because the curated PS3 dependency
prefix does not yet contain either `RecastNavigationConfig.cmake` or `recastnavigation-config.cmake`.

This is a dependency-inventory result, not a failed engine port. WP-030 intentionally records the first missing port
instead of downloading mutable target dependencies or claiming a complete configure. The resolution is a pinned,
static Cell PPU Recast/Detour package with a CMake config, followed by the next configure blocker in order.

No engine source was changed and no full build or runtime claim is made.
