# WP-460 Cell OpenMW component compile-surface certificate

Status: a fresh real OpenMW 0.51.0 Cell component graph compiles 364 objects
and stops only at the classified native MyGUI/RSX UI renderer boundary

## Accepted source and build surface

The source is OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` with the cumulative accepted Cell
overlays through WP-460. The fresh build uses GCC 13.2.0 for PPU, GNU C++20,
the audited Cell gthread/pthread runtime, PSL1GHT PPU headers, pinned Khronos
headers, ICU 70.1 uc/i18n/data, Bullet 3.17 double precision, OSG 3.6.5 and its
required static plugins, MyGUI 3.4.3, OpenAL Soft 1.23.1, Lua 5.4.8, and SQLite
3.41.1 with the native Cell VFS.

The WP-460 overlay is fail-closed. It requires every target include and
runtime archive and emits `Cell engine compile/runtime surface wired; WP-460
validation active` only after wiring the accepted surface. Generated Ninja
rules contain `-std=gnu++20`, `_GLIBCXX11_USE_C99_STDIO=1`, the four gthread
definitions, `__PSL1GHT__=1`, `INCLUDE_NP=1`, and the scoped include order.
They contain no bogus `/source/BEFORE` include.

A separate PPU check proves that the GNU/newlib declarations and definitions
used by the engine compile and link. It encodes a zero exit only when
`strnlen("cell") == 4` and `std::to_string(1.25f) == "1.250000"`, but the ELF
was not executed, so those values are not a runtime claim. Its
2,350,072-byte ELF has SHA-256
`d50a7279467bded366b7abd76e7c67f7a49dc86185e06f4775fc8570cacd891b`;
`ppu-size` reports 353,589 text, 9,480 data, 265,408 BSS, and 628,477 total
bytes. This is a compile/link surface check, not a runtime certificate.

## Clean acceptance result

| Evidence | Result |
|---|---:|
| Configure and generate | pass |
| Generated target steps | 442 |
| Successful `components` objects | 364 |
| Component compile attempts | 365 |
| Minimum object gate | 300 |
| Missing-header failure before boundary | no |
| Full `components` archive | not produced |
| Full OpenMW executable/EBOOT | not produced |

The 5,694-byte fresh configure log has SHA-256
`5ecba517fe088afac4fafa9f0d5dced6a4352490cafcc0a6fc22a5c47220b9df`.
The 43,343-byte component log has SHA-256
`d3e3311609f354adcb100d7247d10da3123b0828921d49a06deccb31879c0bde`.
Both are ignored local evidence under
`/home/kevums/.cache/openmw-ps3/wp460-final`; the tracked script reproduces and
classifies them. After the clean compile, the final classifier was hardened to
reject errors outside the accepted MyGUI source and any link failure; that
final predicate was replayed successfully against this accepted log.

The completed objects span the real engine component graph: Lua and
localization; BSA/VFS and resource management; shaders and scene utilities;
NIF/OSG and Bullet loading; the complete selected ESM3 and ESM4 record sets;
stereo; files and configuration; the Morrowind script compiler/interpreter;
terrain; and the non-draw MyGUI platform units. Previously observed Cell gaps
in YAML NaN handling, nextafter, navmesh rounding, shadow floating formatting,
`strnlen`, platform paths, and terminal colour detection all compile in this
fresh run.

## Classified next boundary

Compilation stops at
`components/myguiplatform/myguirendermanager.cpp`, where upstream's drawable
uses legacy desktop client arrays:

- `glEnableClientState` / `glDisableClientState`
- `GL_TEXTURE_COORD_ARRAY` and `GL_COLOR_ARRAY`
- `glVertexPointer`, `glColorPointer`, and `glTexCoordPointer`

Those APIs are intentionally absent from the pinned core Khronos surface and
are not native RSX commands. The accepted action is an explicit MyGUI UI packet
bridge carrying vertices, packed colour, UVs, texture binding, blend/scissor
state, and triangle submission into the native renderer. A declaration shim
or no-op implementation is rejected because it would hide a missing UI.

## Tracked reproduction inputs

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `wp460-cell-engine-compile-surface.patch` | 9,015 | `c44e330665e7ccf40b1fe8620c7eaa92c5bfc8db364d8dc2e0540352d487dfd7` |
| scoped Bullet `memory.h` | 157 | `1063f67415e59b763d8104df469f5bc3a2b65acf6c9d6a683edaf716a043f97f` |
| WP-460 wrapper | 362 | `f4bb25613d752173f5e5de50d26231dc3c856a4f9eb4331700ad193ae9f5571e` |
| cumulative OpenMW probe | 23,178 | `3509c70f7e619460a6647046bad1ac6aec2de6945c9ce02c985737fa66f4714c` |

Reproduce with `scripts/probe-openmw-components-wp460.sh` and fresh
`OPENMW_PS3_OPENMW_CONFIGURE_WORK_ROOT`, supplying the cumulative dependency
prefixes through WP-455. The script succeeds only when the graph reaches the
exact classified renderer boundary with at least 300 completed objects.

No RPCS3 or physical PS3 run is required because WP-460 creates no executable.
Not claimed: component archive completion, full engine link, runtime or
gameplay correctness, final memory footprint, 720p/60, 1080p/30, frame-packed
stereo, Move/camera behavior, CECHA/B offload, or physical-console timing.
