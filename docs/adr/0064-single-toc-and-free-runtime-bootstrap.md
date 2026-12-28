# ADR 0064: link one PPU TOC and bootstrap the free runtime payload

## Status

Accepted for WP-550.

## Context

WP-545 transferred one RSX context successfully, then failed after shell
readiness because direct calls crossed linker-created PPU TOC domains without
a reliable `r2` handoff. The failed image's `.got` was only 12,608 bytes above
the 64 KiB single-TOC limit. SQLite and the bounded FFmpeg profile accounted
for enough global TOC data to remove that excess. Once the ABI fault was gone,
startup exposed two independent deployment assumptions: Newlib rejected the
host-style `/tmp` crash path, and relative `USRDIR` paths did not resolve from
the guest process working directory.

## Decision

- Compile the Cell SQLite, libpng, and FFmpeg archives with
  `-mminimal-toc`. Audit every member's global `.toc` section rather than
  trusting a stale configured build directory.
- Link the complete OpenMW PPU image with `--no-multi-toc` and fail packaging
  unless its `.got` remains below 65,536 bytes.
- Use `/dev_hdd0/tmp` for crash logs and `/app_home` as the executable/data
  mount. Force the PS3 CMake cache paths so an older `USRDIR` value cannot
  survive reconfiguration.
- Package generated `openmw.cfg`, `defaults.bin`, and the upstream OpenMW
  resource tree beside the EBOOT. Reject commercial masters, archives, mods,
  media, and distribution archives from this engine update.
- Separate three runtime statements: ABI stability, free-runtime bootstrap,
  and a still-running content-backed engine. A peaceful no-content exit proves
  the first two, not gameplay.

## Results

The diagnostic ELF has a 51,504-byte `.got`, links with one TOC, and reproduces
exactly on an immediate no-op build. RPCS3 0.0.42's static interpreter loads
`/app_home/openmw/openmw.cfg`, `defaults.bin`, and `resources/version` with no
access violation, unknown function, RSX allocation failure, or fatal startup
error. It then reaches the explicit user-owned content boundary and exits
peacefully because the no-assets package contains no ESM, ESP, OMWGAME, or
OMWADDON.

## Consequences

The cross-TOC/Newlib crash is closed and the engine's redistributable runtime
payload is now complete. The v0.82 package is an emulator-tested bootstrap,
not a playable release. The next runtime gate must mount Kevin's externally
owned, hash-locked GOTY data without placing it in Git or the engine package,
then keep the engine alive through content loading and the first rendered game
frame. The production build cache remains interactive with diagnostic pre-game
automation disabled.
