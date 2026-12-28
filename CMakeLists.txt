cmake_minimum_required(VERSION 3.20)

project(OpenMWPS3Bootstrap VERSION 0.1.0 LANGUAGES C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

option(OPENMW_PS3_BUILD_RECAST_PROBE
    "Build the WP-360 pinned Recast/Detour contract probe" OFF)
option(OPENMW_PS3_BUILD_LZ4_PROBE
    "Build the WP-370 pinned LZ4 contract probe" OFF)
option(OPENMW_PS3_BUILD_PTHREAD_PROBE
    "Build the WP-390 pthread runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_GTHREAD_PROBE
    "Build the WP-395 C++ gthread runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_ICU_PROBE
    "Build the WP-405 pinned ICU runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_FFMPEG_PROBE
    "Build the WP-410 bounded FFmpeg media contract probe" OFF)
option(OPENMW_PS3_BUILD_BULLET_PROBE
    "Build the WP-415 double-precision Bullet collision contract probe" OFF)
option(OPENMW_PS3_BUILD_OSG_PROBE
    "Build the WP-420 OSG/OpenThreads front-end contract probe" OFF)
option(OPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE
    "Build the WP-425 complete OpenMW OSG component contract probe" OFF)
option(OPENMW_PS3_BUILD_OSG_PLUGINS_PROBE
    "Build the WP-430 static OSG plugin registration and codec contract probe" OFF)
option(OPENMW_PS3_BUILD_BOOST_PROBE
    "Build the WP-435 pinned Boost runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_MYGUI_PROBE
    "Build the WP-440 pinned MyGUI core runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_OPENAL_PROBE
    "Build the WP-445 pinned OpenAL Soft runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_LUA_PROBE
    "Build the WP-450 pinned standard Lua runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_SQLITE_PROBE
    "Build the WP-455 pinned SQLite3 native VFS runtime contract probe" OFF)
option(OPENMW_PS3_BUILD_TES3MP_PROBE
    "Build the WP-685 TES3MP 0.8.1 transport and handshake probe" OFF)
set(OPENMW_PS3_OSG_STARTUP_LEVEL "4" CACHE STRING
    "WP-420 diagnostic startup level (0=minimal, 1=OpenThreads, 2=OSG version, 3=scene, 4=full contract)")
set(OPENMW_PS3_MYGUI_STARTUP_LEVEL "6" CACHE STRING
    "WP-440 diagnostic startup level (0=minimal through 6=full MyGUI contract)")
set(OPENMW_PS3_OPENAL_STARTUP_LEVEL "5" CACHE STRING
    "WP-445 diagnostic startup level (0=minimal through 5=full OpenAL contract)")
set(OPENMW_PS3_LUA_STARTUP_LEVEL "6" CACHE STRING
    "WP-450 diagnostic startup level (0=minimal through 6=full Lua contract)")
set(OPENMW_PS3_SQLITE_STARTUP_LEVEL "6" CACHE STRING
    "WP-455 diagnostic startup level (0=minimal through 6=full SQLite3 contract)")
set(OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT "" CACHE FILEPATH
    "PPU libstdc++ globals_io object with iostream startup ordered after PSL1GHT runtime constructors")

if(CMAKE_SYSTEM_NAME STREQUAL "Generic" AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
    # newlib 1.20 hides required C99 stdio declarations under __STRICT_ANSI__.
    # gnu++20 retains the C++20 language mode while exposing that target libc API.
    set(CMAKE_CXX_EXTENSIONS ON)
    add_subdirectory(platform/ps3/probe)
    option(OPENMW_PS3_BUILD_MOVE_PROBE
        "Build the WP-310 PlayStation Eye/GEM capability probe" OFF)
    if(OPENMW_PS3_BUILD_MOVE_PROBE)
        add_subdirectory(platform/ps3/input)
    endif()
    option(OPENMW_PS3_BUILD_PREGAME_PROBE
        "Build the WP-350 native pre-game input shell" OFF)
    if(OPENMW_PS3_BUILD_PREGAME_PROBE)
        add_subdirectory(platform/ps3/frontend)
    endif()
    option(OPENMW_PS3_BUILD_RSX_PROBE "Build the WP-100 native RSX microtest" OFF)
    if(OPENMW_PS3_BUILD_RSX_PROBE)
        add_subdirectory(platform/ps3/rsx)
    endif()
    if(OPENMW_PS3_BUILD_TES3MP_PROBE)
        add_subdirectory(platform/ps3/multiplayer)
    endif()
    if(OPENMW_PS3_BUILD_RECAST_PROBE OR OPENMW_PS3_BUILD_LZ4_PROBE
        OR OPENMW_PS3_BUILD_PTHREAD_PROBE OR OPENMW_PS3_BUILD_GTHREAD_PROBE
        OR OPENMW_PS3_BUILD_ICU_PROBE OR OPENMW_PS3_BUILD_FFMPEG_PROBE
        OR OPENMW_PS3_BUILD_BULLET_PROBE OR OPENMW_PS3_BUILD_OSG_PROBE
        OR OPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE
        OR OPENMW_PS3_BUILD_OSG_PLUGINS_PROBE
        OR OPENMW_PS3_BUILD_BOOST_PROBE
        OR OPENMW_PS3_BUILD_MYGUI_PROBE
        OR OPENMW_PS3_BUILD_OPENAL_PROBE
        OR OPENMW_PS3_BUILD_LUA_PROBE
        OR OPENMW_PS3_BUILD_SQLITE_PROBE)
        add_subdirectory(platform/ps3/deps)
    endif()
else()
    set(CMAKE_CXX_EXTENSIONS OFF)
    include(CTest)
    if(BUILD_TESTING)
        add_subdirectory(tests/assets)
        add_subdirectory(tests/endian)
        add_subdirectory(tests/input)
        add_subdirectory(tests/multiplayer)
        add_subdirectory(tests/renderer)
    endif()
    if(OPENMW_PS3_BUILD_RECAST_PROBE OR OPENMW_PS3_BUILD_LZ4_PROBE
        OR OPENMW_PS3_BUILD_PTHREAD_PROBE OR OPENMW_PS3_BUILD_GTHREAD_PROBE
        OR OPENMW_PS3_BUILD_ICU_PROBE OR OPENMW_PS3_BUILD_FFMPEG_PROBE
        OR OPENMW_PS3_BUILD_BULLET_PROBE OR OPENMW_PS3_BUILD_OSG_PROBE
        OR OPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE
        OR OPENMW_PS3_BUILD_OSG_PLUGINS_PROBE
        OR OPENMW_PS3_BUILD_BOOST_PROBE
        OR OPENMW_PS3_BUILD_MYGUI_PROBE
        OR OPENMW_PS3_BUILD_OPENAL_PROBE
        OR OPENMW_PS3_BUILD_LUA_PROBE
        OR OPENMW_PS3_BUILD_SQLITE_PROBE)
        add_subdirectory(platform/ps3/deps)
    endif()
    if(OPENMW_PS3_BUILD_TES3MP_PROBE)
        add_subdirectory(platform/ps3/multiplayer)
    endif()
endif()
