# WP-600 64 KiB heap and sustained native title menu

## Result

WP-600 removes the reproducible Cell-main-memory failure in the owned-GOTY
native title/menu workload. The v1.08 diagnostic runtime remained active for
the complete 207.347-second pinned RPCS3 observation, crossed the loader
boundary, produced `fatal_lines=0`, and restored the emulator configuration
byte-for-byte.

This proves a sustained 1280x720 title/menu loop with Morrowind, Tribunal, and
Bloodmoon loaded. It does not yet prove interactive menu navigation, a loaded
gameplay cell, physical-console behavior, or any final frame-rate target.

## Memory changes

- The PSL1GHT newlib heap preserves its 256 MiB virtual arena but backs growth
  with 64 KiB physical pages instead of 1 MiB pages. The overlay is applied to
  pinned PSL1GHT commit `e965e3d895e13f4d6118e14556e7791967060ce6` by a
  separate-prefix builder; the verified WP-535 runtime prefix is not modified.
- The 2 MiB RSX context host region remains explicitly 1 MiB-page-backed and
  bypasses the newlib heap. Both the pre-game display and native game renderer
  use the same allocation/free helpers.
- PS3 audio streams allocate their decode buffer once and reuse it. The
  single-threaded PS3 MyGUI path retains one frame batch and one OSG vertex
  buffer instead of desktop/stereo double- and quad-buffer counts.
- Native world and UI uploads keep at most 256 KiB of CPU pixel staging after
  a synchronous RSX texture upload. Larger loading/title-image buffers are
  released to the heap immediately, while the uploaded textures remain in RSX
  local memory.

The 64 KiB heap alone reached the native menu but failed after 72.429 seconds
with only `0xa000` bytes available and a top-level `std::bad_alloc`. Releasing
the completed texture staging allocation removed that deterministic failure
and allowed later title/menu allocations to reuse the freed heap block.

## Runtime evidence

- Failing comparison:
  `reports/runtime/wp600-owned-goty-smoke-rpcs3-0042-interpreter-v32-64k-heap-rsx-system-pages`
- Passing evidence:
  `reports/runtime/wp600-owned-goty-smoke-rpcs3-0042-interpreter-v33-release-large-texture-staging`
- RPCS3: pinned 0.0.42, static PPU interpreter requested and honored
- Native lifecycle and loader-boundary markers: observed
- Elapsed time: 207.347 seconds
- Fatal lines: 0
- Configuration unchanged: yes
- Diagnostic EBOOT SHA-256:
  `899a03083791e6a467e3922ea577ed229d3cfeefd5a98af36bafb3a5de68447c`
- Finalized diagnostic package SHA-256:
  `a33219e3f2066990d28fd3a425dd06ea171bd985cbe030381be401f63075685f`

The passing trace loads all three GOTY master files, initializes Lua 5.4.8 and
OpenAL, starts `music/special/morrowind title.mp3`, loops that title music, and
continues active per-frame state processing until the bounded runner ends it.
The runner intentionally stops RPCS3 after the observation window, so
`exit_code=null` and the absence of guest shutdown counters are expected.

All committed inputs remain free engine/tooling changes. User-owned GOTY data
is mounted from the existing external runtime and is not copied into Git or the
generated update package.
