# WP-030 OpenMW PS3 Dependency Inventory

Upstream commit: `f4bec41444214a7903bebd178389ca22ca13f646`
Runtime cache validation: `validated_contract_not_yet_configure_ready`
Dependencies classified: 19

The size ranges below are planning estimates for linked PPU text and read-only data, not measurements.
Measured `.a` sizes identify what exists in the pinned PS3 toolchain but do not predict final linked size.

## Port matrix

| Dependency | Status | Target policy | Rough MiB | Pinned PS3 candidates |
|---|---|---|---:|---|
| OpenGL renderer API | `renderer_gate` | replace with RsxRenderDevice | 0.5–2.0 | `ppu/lib/librsx.a` (193490 B)<br>`ppu/lib/libgcm_sys.a` (51068 B) |
| OpenSceneGraph and OpenThreads | `renderer_gate` | port minimal front end pending WP 125 WP 130 | 3.0–10.0 | none measured |
| MyGUI | `source_port_required` | static port with fixed panes focus safe area and OSK adapters | 0.75–2.5 | none measured |
| SDL2 | `ps3_portlib_candidate` | reuse for non RSX platform services only where it reduces work | 0.3–1.2 | `portlibs/ppu/lib/libSDL2.a` (2346386 B)<br>`portlibs/ppu/lib/libSDL2main.a` (1708 B) |
| OpenAL | `native_backend_required` | implement OpenMW audio backend over PS3 audio APIs unless a compatible port is proven | 0.1–0.6 | `ppu/lib/libaudio.a` (9842 B)<br>`portlibs/ppu/lib/libspu_sound.a` (16080 B) |
| FFmpeg | `source_port_or_native_adapter_required` | asset inventory driven minimal static build or native decoder adapter | 1.5–5.0 | `ppu/lib/libvdec.a` (5720 B)<br>`portlibs/ppu/lib/libogg.a` (3782246 B)<br>`portlibs/ppu/lib/libvorbisfile.a` (65772 B)<br>`portlibs/ppu/lib/libFLAC.a` (621198 B)<br>`portlibs/ppu/lib/libmad.a` (212636 B)<br>`portlibs/ppu/lib/libfaad.a` (751534 B) |
| Bullet Collision and LinearMath | `source_port_required` | cross build static double precision then profile | 1.0–3.0 | none measured |
| Boost iostreams and program_options | `source_port_required` | cross build only linked components and remove program options from console boot path later | 0.5–2.5 | none measured |
| ICU uc, i18n, and data | `source_port_required_high_memory_risk` | cross build with explicit locale data filter and host tools | 2.0–12.0 | none measured |
| yaml-cpp | `ps3_portlib_candidate` | validate existing static port then pin source and flags | 0.4–1.5 | `portlibs/ppu/lib/libyaml-cpp.a` (4260024 B) |
| Lua interpreter | `source_port_required` | standard Lua first no LuaJIT | 0.2–0.8 | none measured |
| sol3 and OpenMW sol configuration | `bundled_compile_validation_required` | retain bundled headers and measure template code size | 0.5–2.0 | none measured |
| LZ4 | `source_port_required` | small static port then optional SPU job after correctness | 0.05–0.2 | none measured |
| zlib | `ps3_portlib_candidate` | validate existing static port then optional SPU job | 0.1–0.3 | `portlibs/ppu/lib/libz.a` (202186 B) |
| RecastNavigation and Detour | `source_port_required` | static source port preserve for navigation and ArcDash validation | 0.5–2.0 | none measured |
| SQLite3 | `source_port_required` | cross build amalgamation static with minimal features | 0.4–1.2 | none measured |
| Freetype, JPEG, PNG, DDS/TGA/BMP loaders | `mixed_ps3_candidates_and_renderer_gate` | retain only asset inventory proven plugins and evaluate native JPEG PNG decoders | 0.5–2.0 | `portlibs/ppu/lib/libfreetype.a` (1518228 B)<br>`portlibs/ppu/lib/libjpeg.a` (603250 B)<br>`portlibs/ppu/lib/libpng14.a` (423254 B)<br>`ppu/lib/libjpgdec.a` (12218 B)<br>`ppu/lib/libpngdec.a` (20374 B) |
| TinyXML and OICS | `bundled_compile_validation_required` | retain bundled source and validate endian file paths | 0.1–0.6 | none measured |
| Base64 and smhasher | `bundled_low_risk` | retain and compile test | 0.02–0.2 | none measured |

## Minimal target switches

The initial-cache preset keeps only the game runtime, standard Lua, static libraries, and curated prebuilt
dependency discovery. It intentionally does not use target-side FetchContent.

| Cache variable | Value |
|---|---:|
| `BUILD_BENCHMARKS` | `OFF` |
| `BUILD_BSATOOL` | `OFF` |
| `BUILD_BULLETOBJECTTOOL` | `OFF` |
| `BUILD_COMPONENTS_TESTS` | `OFF` |
| `BUILD_DOCS` | `OFF` |
| `BUILD_ESMTOOL` | `OFF` |
| `BUILD_ESSIMPORTER` | `OFF` |
| `BUILD_LAUNCHER` | `OFF` |
| `BUILD_MWINIIMPORTER` | `OFF` |
| `BUILD_NAVMESHTOOL` | `OFF` |
| `BUILD_NIFTEST` | `OFF` |
| `BUILD_OPENCS` | `OFF` |
| `BUILD_OPENCS_TESTS` | `OFF` |
| `BUILD_OPENMW` | `ON` |
| `BUILD_OPENMW_TESTS` | `OFF` |
| `BUILD_SHARED_LIBS` | `OFF` |
| `BUILD_WITH_CODE_COVERAGE` | `OFF` |
| `BUILD_WIZARD` | `OFF` |
| `BULLET_STATIC` | `ON` |
| `DEPLOY_QT_TRANSLATIONS` | `OFF` |
| `MYGUI_STATIC` | `ON` |
| `OPENMW_GL4ES_MANUAL_INIT` | `OFF` |
| `OPENMW_LTO_BUILD` | `OFF` |
| `OPENMW_UNITY_BUILD` | `OFF` |
| `OPENMW_USE_SYSTEM_BULLET` | `ON` |
| `OPENMW_USE_SYSTEM_ICU` | `ON` |
| `OPENMW_USE_SYSTEM_MYGUI` | `ON` |
| `OPENMW_USE_SYSTEM_OSG` | `ON` |
| `OPENMW_USE_SYSTEM_RECASTNAVIGATION` | `ON` |
| `OPENMW_USE_SYSTEM_SQLITE3` | `ON` |
| `OPENMW_USE_SYSTEM_YAML_CPP` | `ON` |
| `OSG_STATIC` | `ON` |
| `PRECOMPILE_HEADERS_WITH_MSVC` | `OFF` |
| `QT_STATIC` | `OFF` |
| `RECASTNAVIGATION_STATIC` | `ON` |
| `USE_LUAJIT` | `OFF` |
| `USE_QT` | `OFF` |
| `USE_SYSTEM_TINYXML` | `OFF` |
| `YAML_CPP_STATIC` | `ON` |

## Upstream source footprint

These are source counts at the pinned commit, useful for relative port-surface sizing only.

| Source group | Files | Lines | Bytes |
|---|---:|---:|---:|
| `apps/openmw` | 800 | 177987 | 6783622 |
| `components` | 1130 | 152119 | 5264303 |
| `extern/Base64` | 1 | 130 | 5099 |
| `extern/oics` | 19 | 8874 | 262278 |
| `extern/osg-ffmpeg-videoplayer` | 10 | 2003 | 56090 |
| `extern/smhasher` | 2 | 185 | 4962 |
| `extern/sol3` | 117 | 32836 | 1177655 |
| `extern/sol_config` | 1 | 18 | 419 |

## Dependencies eliminated from the target

- **Qt6:** launcher, wizard, OpenCS, and their tests are disabled
- **libunshield:** installation wizard is disabled
- **GoogleTest/GMock:** target tests are disabled and host tests remain host-side
- **Google Benchmark:** benchmarks are disabled
- **Sphinx/Doxygen:** documentation build is disabled
- **X11/Fontconfig:** desktop Linux windowing is not part of the Generic Cell target
- **collada-dom/DAE plugin:** not required by the legal GOTY content baseline; keep disabled unless asset inventory proves a need

## Gate result

The minimal cache is a validated configuration contract, not a claim that OpenMW can configure for PS3 today.
The blocking chain is OSG/OpenGL front-end selection, followed by cross-built ICU, Bullet, MyGUI, Boost,
Recast, SQLite, Lua, LZ4, FFmpeg/audio, and their endian/ABI fixtures. SDL2, yaml-cpp, zlib, image codecs,
and native RSX/audio/video libraries are present only as candidates until compile, ABI, license, and runtime
tests pass. WP-130 remains the go/pivot gate before full engine integration.
