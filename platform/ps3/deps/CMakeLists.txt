if(OPENMW_PS3_BUILD_RECAST_PROBE)
    find_package(RecastNavigation REQUIRED CONFIG)
    add_executable(openmw_ps3_recast_probe
        RecastContract.cpp
        RecastContract.hpp)
    set_target_properties(openmw_ps3_recast_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_recast_probe)
    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_recast_probe PROPERTIES SUFFIX ".elf")
        target_include_directories(openmw_ps3_recast_probe BEFORE PRIVATE
            "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include")
        target_compile_definitions(openmw_ps3_recast_probe PRIVATE
            __PSL1GHT__=1
            _GNU_SOURCE=1
            _POSIX_C_SOURCE=200809L)
        target_link_directories(openmw_ps3_recast_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_recast_probe PRIVATE rt lv2 m)
    else()
        target_compile_features(openmw_ps3_recast_probe PRIVATE cxx_std_20)
        if(BUILD_TESTING)
            add_test(NAME recast_contract COMMAND openmw_ps3_recast_probe)
        endif()
    endif()
    target_compile_options(openmw_ps3_recast_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_link_libraries(openmw_ps3_recast_probe PRIVATE
        RecastNavigation::Detour
        RecastNavigation::Recast)
endif()

if(OPENMW_PS3_BUILD_OPENAL_PROBE)
    if(NOT OPENMW_PS3_OPENAL_STARTUP_LEVEL MATCHES "^[0-5]$")
        message(FATAL_ERROR
            "OPENMW_PS3_OPENAL_STARTUP_LEVEL must be an integer from 0 through 5")
    endif()
    add_executable(openmw_ps3_openal_probe
        OpenAlContract.cpp
        OpenAlContract.hpp)
    set_target_properties(openmw_ps3_openal_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_openal_probe)
    target_compile_features(openmw_ps3_openal_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_openal_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_openal_probe PRIVATE
        AL_LIBTYPE_STATIC=1
        AL_ALEXT_PROTOTYPES=1
        OPENMW_PS3_OPENAL_STARTUP_LEVEL=${OPENMW_PS3_OPENAL_STARTUP_LEVEL})

    find_path(OPENMW_PS3_OPENAL_INCLUDE_DIR NAMES AL/al.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_OPENAL_LIBRARY NAMES openal
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_openal_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_OPENAL_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_openal_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_openal_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_openal_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_openal_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_openal_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        if(NOT EXISTS "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}")
            message(FATAL_ERROR
                "OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT must name the validated PPU compatibility object")
        endif()
        file(SHA256 "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}"
            _openmw_ps3_libstdcxx_globals_sha)
        if(NOT _openmw_ps3_libstdcxx_globals_sha STREQUAL
            "63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536")
            message(FATAL_ERROR
                "OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT does not match the pinned GCC 13.2 compatibility object")
        endif()
        target_link_libraries(openmw_ps3_openal_probe PRIVATE
            "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}"
            "-Wl,--start-group"
            "${OPENMW_PS3_OPENAL_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            stdc++
            "-Wl,--end-group"
            audio rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_openal_probe PRIVATE
            "${OPENMW_PS3_OPENAL_LIBRARY}"
            Threads::Threads ${CMAKE_DL_LIBS} m)
        if(BUILD_TESTING)
            add_test(NAME openal_contract COMMAND openmw_ps3_openal_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_LUA_PROBE)
    if(NOT OPENMW_PS3_LUA_STARTUP_LEVEL MATCHES "^[0-6]$")
        message(FATAL_ERROR
            "OPENMW_PS3_LUA_STARTUP_LEVEL must be an integer from 0 through 6")
    endif()
    add_executable(openmw_ps3_lua_probe
        LuaContract.cpp
        LuaContract.hpp)
    set_target_properties(openmw_ps3_lua_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_lua_probe)
    target_compile_features(openmw_ps3_lua_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_lua_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_lua_probe PRIVATE
        OPENMW_PS3_LUA_STATIC=1
        OPENMW_PS3_LUA_STARTUP_LEVEL=${OPENMW_PS3_LUA_STARTUP_LEVEL})

    find_path(OPENMW_PS3_LUA_INCLUDE_DIR NAMES lua.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_LUA_LIBRARY NAMES lua lua5.4 lua54
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_lua_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_LUA_INCLUDE_DIR}")
    target_link_libraries(openmw_ps3_lua_probe PRIVATE
        "${OPENMW_PS3_LUA_LIBRARY}" m)

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_lua_probe PROPERTIES SUFFIX ".elf")
        target_include_directories(openmw_ps3_lua_probe SYSTEM BEFORE PRIVATE
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_lua_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1)
        target_compile_options(openmw_ps3_lua_probe PRIVATE
            -include
            "${CMAKE_SOURCE_DIR}/overlays/lua-5.4.8/lua-ps3-cxx-limits.hpp")
        target_link_directories(openmw_ps3_lua_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_lua_probe PRIVATE rt lv2)
    elseif(BUILD_TESTING)
        add_test(NAME lua_contract COMMAND openmw_ps3_lua_probe)
    endif()
endif()

if(OPENMW_PS3_BUILD_SQLITE_PROBE)
    if(NOT OPENMW_PS3_SQLITE_STARTUP_LEVEL MATCHES "^[0-6]$")
        message(FATAL_ERROR
            "OPENMW_PS3_SQLITE_STARTUP_LEVEL must be an integer from 0 through 6")
    endif()
    add_executable(openmw_ps3_sqlite_probe
        SqliteContract.cpp
        SqliteContract.hpp
        "${CMAKE_SOURCE_DIR}/overlays/sqlite-3.41.1/openmw-ps3-vfs.cpp"
        "${CMAKE_SOURCE_DIR}/overlays/sqlite-3.41.1/openmw-ps3-vfs.hpp")
    set_target_properties(openmw_ps3_sqlite_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_sqlite_probe)
    target_compile_features(openmw_ps3_sqlite_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_sqlite_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_sqlite_probe PRIVATE
        OPENMW_PS3_SQLITE_STATIC=1
        OPENMW_PS3_SQLITE_STARTUP_LEVEL=${OPENMW_PS3_SQLITE_STARTUP_LEVEL})

    find_path(OPENMW_PS3_SQLITE_INCLUDE_DIR NAMES sqlite3.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_SQLITE_LIBRARY NAMES sqlite3
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_sqlite_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_SQLITE_INCLUDE_DIR}")
    target_link_libraries(openmw_ps3_sqlite_probe PRIVATE
        "${OPENMW_PS3_SQLITE_LIBRARY}" m)

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        find_library(OPENMW_PS3_SQLITE_PTHREAD_LIBRARY NAMES pthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        set_target_properties(openmw_ps3_sqlite_probe PROPERTIES SUFFIX ".elf")
        target_include_directories(openmw_ps3_sqlite_probe SYSTEM BEFORE PRIVATE
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_sqlite_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1)
        target_link_directories(openmw_ps3_sqlite_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_sqlite_probe PRIVATE
            "${OPENMW_PS3_SQLITE_PTHREAD_LIBRARY}" rt lv2)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_sqlite_probe PRIVATE Threads::Threads)
        if(BUILD_TESTING)
            add_test(NAME sqlite_contract COMMAND openmw_ps3_sqlite_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_GTHREAD_PROBE)
    add_executable(openmw_ps3_gthread_probe
        GthreadContract.cpp
        GthreadContract.hpp)
    set_target_properties(openmw_ps3_gthread_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_gthread_probe)
    target_compile_features(openmw_ps3_gthread_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_gthread_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_gthread_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_gthread_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_gthread_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_gthread_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_gthread_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_gthread_probe PRIVATE
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_gthread_probe PRIVATE Threads::Threads)
        if(BUILD_TESTING)
            add_test(NAME gthread_contract COMMAND openmw_ps3_gthread_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_ICU_PROBE)
    add_executable(openmw_ps3_icu_probe
        IcuContract.cpp
        IcuContract.hpp)
    set_target_properties(openmw_ps3_icu_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_icu_probe)
    target_compile_features(openmw_ps3_icu_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_icu_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)

    find_path(OPENMW_PS3_ICU_INCLUDE_DIR NAMES unicode/utypes.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_ICU_I18N_INCLUDE_DIR NAMES unicode/msgfmt.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_ICU_I18N_LIBRARY NAMES icui18n
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_ICU_UC_LIBRARY NAMES icuuc
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_ICU_DATA_LIBRARY NAMES icudata
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_icu_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_ICU_INCLUDE_DIR}"
        "${OPENMW_PS3_ICU_I18N_INCLUDE_DIR}")

    set(_openmw_ps3_icu_runtime_data_path
        "${OPENMW_PS3_ICU_RUNTIME_DATA_PATH}")
    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu"
        AND NOT _openmw_ps3_icu_runtime_data_path)
        set(_openmw_ps3_icu_runtime_data_path
            "/app_home/icudt70b.dat")
    endif()
    if(_openmw_ps3_icu_runtime_data_path)
        target_compile_definitions(openmw_ps3_icu_probe PRIVATE
            OPENMW_PS3_ICU_DATA_PATH="${_openmw_ps3_icu_runtime_data_path}")
    endif()

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_icu_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_icu_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_icu_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_icu_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_icu_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_icu_probe PRIVATE
            "${OPENMW_PS3_ICU_I18N_LIBRARY}"
            "${OPENMW_PS3_ICU_UC_LIBRARY}"
            "${OPENMW_PS3_ICU_DATA_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_icu_probe PRIVATE
            "${OPENMW_PS3_ICU_I18N_LIBRARY}"
            "${OPENMW_PS3_ICU_UC_LIBRARY}"
            "${OPENMW_PS3_ICU_DATA_LIBRARY}"
            Threads::Threads dl m)
        if(BUILD_TESTING)
            add_test(NAME icu_contract COMMAND openmw_ps3_icu_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_FFMPEG_PROBE)
    add_executable(openmw_ps3_ffmpeg_probe
        FfmpegContract.cpp
        FfmpegContract.hpp)
    set_target_properties(openmw_ps3_ffmpeg_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_ffmpeg_probe)
    target_compile_features(openmw_ps3_ffmpeg_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_ffmpeg_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)

    find_path(OPENMW_PS3_FFMPEG_INCLUDE_DIR NAMES libavcodec/avcodec.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_FFMPEG_AVFORMAT_LIBRARY NAMES avformat
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_FFMPEG_AVCODEC_LIBRARY NAMES avcodec
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_FFMPEG_AVUTIL_LIBRARY NAMES avutil
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_FFMPEG_SWSCALE_LIBRARY NAMES swscale
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_FFMPEG_SWRESAMPLE_LIBRARY NAMES swresample
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_ffmpeg_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_FFMPEG_INCLUDE_DIR}")

    set(_openmw_ps3_ffmpeg_bink_path "${OPENMW_PS3_FFMPEG_BINK_PATH}")
    set(_openmw_ps3_ffmpeg_mp3_path "${OPENMW_PS3_FFMPEG_MP3_PATH}")
    set(_openmw_ps3_ffmpeg_wav_path "${OPENMW_PS3_FFMPEG_WAV_PATH}")
    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        if(NOT _openmw_ps3_ffmpeg_bink_path)
            set(_openmw_ps3_ffmpeg_bink_path "/app_home/wp410-video.bik")
        endif()
        if(NOT _openmw_ps3_ffmpeg_mp3_path)
            set(_openmw_ps3_ffmpeg_mp3_path "/app_home/wp410-audio.mp3")
        endif()
        if(NOT _openmw_ps3_ffmpeg_wav_path)
            set(_openmw_ps3_ffmpeg_wav_path "/app_home/wp410-audio.wav")
        endif()
        set_target_properties(openmw_ps3_ffmpeg_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        target_compile_definitions(openmw_ps3_ffmpeg_probe PRIVATE
            __PSL1GHT__=1)
        target_include_directories(openmw_ps3_ffmpeg_probe SYSTEM BEFORE PRIVATE
            "${PSL1GHT_ROOT}/ppu/include")
        target_link_directories(openmw_ps3_ffmpeg_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
    endif()
    foreach(_media bink mp3 wav)
        if(NOT _openmw_ps3_ffmpeg_${_media}_path)
            message(FATAL_ERROR
                "OPENMW_PS3_FFMPEG_${_media}_PATH is required for host probes")
        endif()
    endforeach()
    target_compile_definitions(openmw_ps3_ffmpeg_probe PRIVATE
        OPENMW_PS3_FFMPEG_BINK_PATH="${_openmw_ps3_ffmpeg_bink_path}"
        OPENMW_PS3_FFMPEG_MP3_PATH="${_openmw_ps3_ffmpeg_mp3_path}"
        OPENMW_PS3_FFMPEG_WAV_PATH="${_openmw_ps3_ffmpeg_wav_path}")

    target_link_libraries(openmw_ps3_ffmpeg_probe PRIVATE
        "-Wl,--start-group"
        "${OPENMW_PS3_FFMPEG_AVFORMAT_LIBRARY}"
        "${OPENMW_PS3_FFMPEG_AVCODEC_LIBRARY}"
        "${OPENMW_PS3_FFMPEG_SWSCALE_LIBRARY}"
        "${OPENMW_PS3_FFMPEG_SWRESAMPLE_LIBRARY}"
        "${OPENMW_PS3_FFMPEG_AVUTIL_LIBRARY}"
        "-Wl,--end-group"
        m)
    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        # Pull librt before newlib's lazy lock object. Both use constructor
        # priority 105; this established order initializes newlib's metalock
        # before librt's path-state constructor calls strdup.
        target_link_libraries(openmw_ps3_ffmpeg_probe PRIVATE rt lv2)
    elseif(BUILD_TESTING)
        add_test(NAME ffmpeg_contract COMMAND openmw_ps3_ffmpeg_probe)
    endif()
endif()

if(OPENMW_PS3_BUILD_BULLET_PROBE)
    add_executable(openmw_ps3_bullet_probe
        BulletContract.cpp
        BulletContract.hpp)
    set_target_properties(openmw_ps3_bullet_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_bullet_probe)
    target_compile_features(openmw_ps3_bullet_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_bullet_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_bullet_probe PRIVATE
        BT_USE_DOUBLE_PRECISION=1
        BT_THREADSAFE=1)

    find_path(OPENMW_PS3_BULLET_INCLUDE_DIR NAMES btBulletCollisionCommon.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_BULLET_COLLISION_LIBRARY NAMES BulletCollision
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_BULLET_LINEAR_MATH_LIBRARY NAMES LinearMath
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_bullet_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_BULLET_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        foreach(_required
            OPENMW_PS3_GTHREAD_INCLUDE_DIR
            OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR
            OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY)
            if(NOT ${_required})
                message(FATAL_ERROR "${_required} is required for the Cell Bullet probe")
            endif()
        endforeach()
        set_target_properties(openmw_ps3_bullet_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        target_compile_definitions(openmw_ps3_bullet_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_include_directories(openmw_ps3_bullet_probe BEFORE PRIVATE
            "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_bullet_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_link_directories(openmw_ps3_bullet_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_bullet_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_BULLET_COLLISION_LIBRARY}"
            "${OPENMW_PS3_BULLET_LINEAR_MATH_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_bullet_probe PRIVATE
            "${OPENMW_PS3_BULLET_COLLISION_LIBRARY}"
            "${OPENMW_PS3_BULLET_LINEAR_MATH_LIBRARY}"
            Threads::Threads dl m)
        if(BUILD_TESTING)
            add_test(NAME bullet_contract COMMAND openmw_ps3_bullet_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_OSG_PROBE)
    if(NOT OPENMW_PS3_OSG_STARTUP_LEVEL MATCHES "^[0-4]$")
        message(FATAL_ERROR
            "OPENMW_PS3_OSG_STARTUP_LEVEL must be an integer from 0 through 4")
    endif()
    add_executable(openmw_ps3_osg_probe
        OsgContract.cpp
        OsgContract.hpp
        OsgFrontendGlShim.cpp
        OsgFrontendGlShim.hpp)
    set_target_properties(openmw_ps3_osg_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_osg_probe)
    target_compile_features(openmw_ps3_osg_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_osg_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_osg_probe PRIVATE
        OPENMW_PS3_OSG_FRONTEND_ONLY=1
        OPENMW_PS3_OSG_STARTUP_LEVEL=${OPENMW_PS3_OSG_STARTUP_LEVEL})

    find_path(OPENMW_PS3_OSG_INCLUDE_DIR NAMES osg/Node
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR NAMES osg/Version
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GL_INCLUDE_DIR NAMES GL/glcorearb.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_OSG_UTIL_LIBRARY NAMES osgUtil
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_OSG_LIBRARY NAMES osg
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_OPENTHREADS_LIBRARY NAMES OpenThreads
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_osg_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_GL_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_osg_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        target_link_options(openmw_ps3_osg_probe PRIVATE
            -Wl,--gc-sections)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_osg_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_osg_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_osg_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_osg_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_osg_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_OSG_UTIL_LIBRARY}"
            "${OPENMW_PS3_OSG_LIBRARY}"
            "${OPENMW_PS3_OPENTHREADS_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_osg_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_OSG_UTIL_LIBRARY}"
            "${OPENMW_PS3_OSG_LIBRARY}"
            "${OPENMW_PS3_OPENTHREADS_LIBRARY}"
            "-Wl,--end-group"
            Threads::Threads ${CMAKE_DL_LIBS} m)
        if(BUILD_TESTING)
            add_test(NAME osg_contract COMMAND openmw_ps3_osg_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_OSG_COMPONENTS_PROBE)
    add_executable(openmw_ps3_osg_components_probe
        OsgComponentsContract.cpp
        OsgComponentsContract.hpp
        OsgComponentsGlShim.cpp
        OsgFrontendGlShim.cpp
        OsgFrontendGlShim.hpp)
    set_target_properties(openmw_ps3_osg_components_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_osg_components_probe)
    target_compile_features(openmw_ps3_osg_components_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_osg_components_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_osg_components_probe PRIVATE
        OPENMW_PS3_OSG_FRONTEND_ONLY=1)
    target_link_options(openmw_ps3_osg_components_probe PRIVATE
        -Wl,--gc-sections)

    find_path(OPENMW_PS3_OSG_INCLUDE_DIR NAMES osg/Node
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR NAMES osg/Version
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GL_INCLUDE_DIR NAMES GL/glcorearb.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    foreach(_component
        ANIMATION DB GA FX PARTICLE TEXT UTIL SHADOW SIM VIEWER)
        string(TOLOWER "${_component}" _component_lower)
        if(_component STREQUAL "DB")
            set(_component_name osgDB)
        elseif(_component STREQUAL "GA")
            set(_component_name osgGA)
        elseif(_component STREQUAL "FX")
            set(_component_name osgFX)
        else()
            string(SUBSTRING "${_component_lower}" 0 1 _component_first)
            string(SUBSTRING "${_component_lower}" 1 -1 _component_rest)
            string(TOUPPER "${_component_first}" _component_first)
            set(_component_name "osg${_component_first}${_component_rest}")
        endif()
        find_library(OPENMW_PS3_OSG_${_component}_LIBRARY
            NAMES "${_component_name}"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        list(APPEND _openmw_ps3_osg_component_libraries
            "${OPENMW_PS3_OSG_${_component}_LIBRARY}")
    endforeach()
    find_library(OPENMW_PS3_OSG_LIBRARY NAMES osg
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_OPENTHREADS_LIBRARY NAMES OpenThreads
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_osg_components_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_GL_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_osg_components_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_osg_components_probe BEFORE PRIVATE
            "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_osg_components_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_osg_components_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_osg_components_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_osg_components_probe PRIVATE
            "-Wl,--start-group"
            ${_openmw_ps3_osg_component_libraries}
            "${OPENMW_PS3_OSG_LIBRARY}"
            "${OPENMW_PS3_OPENTHREADS_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_osg_components_probe PRIVATE
            "-Wl,--start-group"
            ${_openmw_ps3_osg_component_libraries}
            "${OPENMW_PS3_OSG_LIBRARY}"
            "${OPENMW_PS3_OPENTHREADS_LIBRARY}"
            "-Wl,--end-group"
            Threads::Threads ${CMAKE_DL_LIBS} m)
        if(BUILD_TESTING)
            add_test(NAME osg_components_contract
                COMMAND openmw_ps3_osg_components_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_OSG_PLUGINS_PROBE)
    add_executable(openmw_ps3_osg_plugins_probe
        OsgPluginsContract.cpp
        OsgPluginsContract.hpp
        OsgComponentsGlShim.cpp
        OsgFrontendGlShim.cpp
        OsgFrontendGlShim.hpp)
    set_target_properties(openmw_ps3_osg_plugins_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_osg_plugins_probe)
    target_compile_features(openmw_ps3_osg_plugins_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_osg_plugins_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_osg_plugins_probe PRIVATE
        OPENMW_PS3_OSG_FRONTEND_ONLY=1)
    target_link_options(openmw_ps3_osg_plugins_probe PRIVATE
        -Wl,--gc-sections)

    find_path(OPENMW_PS3_OSG_INCLUDE_DIR NAMES osg/Node
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR NAMES osg/Version
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_path(OPENMW_PS3_OSG_GL_INCLUDE_DIR NAMES GL/glcorearb.h
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    foreach(_plugin BMP DDS FREETYPE JPEG OSG PNG SERIALIZERS_OSG TGA)
        string(TOLOWER "${_plugin}" _plugin_name)
        find_library(OPENMW_PS3_OSGDB_${_plugin}_LIBRARY
            NAMES "osgdb_${_plugin_name}"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        list(APPEND _openmw_ps3_osg_plugin_libraries
            "${OPENMW_PS3_OSGDB_${_plugin}_LIBRARY}")
    endforeach()
    foreach(_library OSG_TEXT OSG_DB OSG_UTIL OSG OPENTHREADS)
        if(_library STREQUAL "OSG_TEXT")
            set(_library_name osgText)
        elseif(_library STREQUAL "OSG_DB")
            set(_library_name osgDB)
        elseif(_library STREQUAL "OSG_UTIL")
            set(_library_name osgUtil)
        elseif(_library STREQUAL "OSG")
            set(_library_name osg)
        else()
            set(_library_name OpenThreads)
        endif()
        find_library(OPENMW_PS3_${_library}_LIBRARY
            NAMES "${_library_name}"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        list(APPEND _openmw_ps3_osg_plugin_core_libraries
            "${OPENMW_PS3_${_library}_LIBRARY}")
    endforeach()
    find_library(OPENMW_PS3_FREETYPE_LIBRARY NAMES freetype
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_JPEG_LIBRARY NAMES jpeg
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_PNG_LIBRARY NAMES png png16 png14
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_ZLIB_LIBRARY NAMES z
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_osg_plugins_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_OSG_GENERATED_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_GL_INCLUDE_DIR}"
        "${OPENMW_PS3_OSG_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_osg_plugins_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_osg_plugins_probe BEFORE PRIVATE
            "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_osg_plugins_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_osg_plugins_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_osg_plugins_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_osg_plugins_probe PRIVATE
            "-Wl,--whole-archive"
            ${_openmw_ps3_osg_plugin_libraries}
            "-Wl,--no-whole-archive"
            "-Wl,--start-group"
            ${_openmw_ps3_osg_plugin_core_libraries}
            "${OPENMW_PS3_FREETYPE_LIBRARY}"
            "${OPENMW_PS3_JPEG_LIBRARY}"
            "${OPENMW_PS3_PNG_LIBRARY}"
            "${OPENMW_PS3_ZLIB_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_osg_plugins_probe PRIVATE
            "-Wl,--whole-archive"
            ${_openmw_ps3_osg_plugin_libraries}
            "-Wl,--no-whole-archive"
            "-Wl,--start-group"
            ${_openmw_ps3_osg_plugin_core_libraries}
            "${OPENMW_PS3_FREETYPE_LIBRARY}"
            "${OPENMW_PS3_JPEG_LIBRARY}"
            "${OPENMW_PS3_PNG_LIBRARY}"
            "${OPENMW_PS3_ZLIB_LIBRARY}"
            "-Wl,--end-group"
            Threads::Threads ${CMAKE_DL_LIBS} m)
        if(BUILD_TESTING)
            add_test(NAME osg_plugins_contract
                COMMAND openmw_ps3_osg_plugins_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_BOOST_PROBE)
    add_executable(openmw_ps3_boost_probe
        BoostContract.cpp
        BoostContract.hpp)
    set_target_properties(openmw_ps3_boost_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_boost_probe)
    target_compile_features(openmw_ps3_boost_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_boost_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)

    find_path(OPENMW_PS3_BOOST_INCLUDE_DIR NAMES boost/version.hpp
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_BOOST_IOSTREAMS_LIBRARY NAMES boost_iostreams
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_BOOST_PROGRAM_OPTIONS_LIBRARY
        NAMES boost_program_options
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    target_include_directories(openmw_ps3_boost_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_BOOST_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_boost_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_boost_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_boost_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_boost_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_boost_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_boost_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_BOOST_PROGRAM_OPTIONS_LIBRARY}"
            "${OPENMW_PS3_BOOST_IOSTREAMS_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_boost_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_BOOST_PROGRAM_OPTIONS_LIBRARY}"
            "${OPENMW_PS3_BOOST_IOSTREAMS_LIBRARY}"
            "-Wl,--end-group"
            Threads::Threads ${CMAKE_DL_LIBS})
        if(BUILD_TESTING)
            add_test(NAME boost_contract COMMAND openmw_ps3_boost_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_MYGUI_PROBE)
    add_executable(openmw_ps3_mygui_probe
        MyGuiContract.cpp
        MyGuiContract.hpp)
    set_target_properties(openmw_ps3_mygui_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_mygui_probe)
    target_compile_features(openmw_ps3_mygui_probe PRIVATE cxx_std_20)
    target_compile_options(openmw_ps3_mygui_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_mygui_probe PRIVATE
        OPENMW_PS3_MYGUI_STARTUP_LEVEL=${OPENMW_PS3_MYGUI_STARTUP_LEVEL}
        MYGUI_STATIC
        MYGUI_DISABLE_PLUGINS
        MYGUI_USE_FREETYPE
        MYGUI_DONT_USE_OBSOLETE)

    find_path(OPENMW_PS3_MYGUI_INCLUDE_DIR NAMES MyGUI.h
        PATH_SUFFIXES MYGUI
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_library(OPENMW_PS3_MYGUI_LIBRARY NAMES MyGUIEngineStatic
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    find_package(Freetype REQUIRED)
    find_package(ZLIB REQUIRED)
    target_include_directories(openmw_ps3_mygui_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_MYGUI_INCLUDE_DIR}")

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_mygui_probe PROPERTIES
            SUFFIX ".elf"
            CXX_EXTENSIONS ON)
        find_path(OPENMW_PS3_GTHREAD_INCLUDE_DIR NAMES bits/gthr-default.h
            PATHS "${CMAKE_SOURCE_DIR}/platform/ps3/toolchain"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_path(OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY
            NAMES openmw_ps3_gthread
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_mygui_probe BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_INCLUDE_DIR}")
        target_include_directories(openmw_ps3_mygui_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_mygui_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1
            _GLIBCXX_HAS_GTHREADS=1
            _GLIBCXX_USE_PTHREAD_RWLOCK_T=1
            _GLIBCXX_USE_SCHED_YIELD=1)
        target_link_directories(openmw_ps3_mygui_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        if(NOT EXISTS "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}")
            message(FATAL_ERROR
                "OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT must name the validated PPU compatibility object")
        endif()
        file(SHA256 "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}"
            _openmw_ps3_libstdcxx_globals_sha)
        if(NOT _openmw_ps3_libstdcxx_globals_sha STREQUAL
            "63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536")
            message(FATAL_ERROR
                "OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT does not match the pinned GCC 13.2 compatibility object")
        endif()
        target_link_libraries(openmw_ps3_mygui_probe PRIVATE
            "${OPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT}"
            "-Wl,--start-group"
            "${OPENMW_PS3_MYGUI_LIBRARY}"
            # Resolve methods for the preceding priority-adjusted standard
            # stream globals before PSL1GHT's runtime archives. The legacy
            # Cell .ctors walker runs entries in reverse; the generated object
            # places ios_base after newlib's heap, syscall, and lock startup.
            stdc++
            Freetype::Freetype
            ZLIB::ZLIB
            "${OPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY}"
            "${OPENMW_PS3_GTHREAD_PTHREAD_LIBRARY}"
            "-Wl,--end-group"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_mygui_probe PRIVATE
            "-Wl,--start-group"
            "${OPENMW_PS3_MYGUI_LIBRARY}"
            Freetype::Freetype
            ZLIB::ZLIB
            "-Wl,--end-group"
            Threads::Threads ${CMAKE_DL_LIBS})
        if(BUILD_TESTING)
            add_test(NAME mygui_contract COMMAND openmw_ps3_mygui_probe)
        endif()
    endif()
endif()

if(OPENMW_PS3_BUILD_LZ4_PROBE)
    find_package(lz4 REQUIRED CONFIG)
    get_filename_component(_openmw_ps3_lz4_prefix
        "${lz4_DIR}/../../.." ABSOLUTE)
    find_path(OPENMW_PS3_LZ4_INCLUDE_DIR NAMES lz4.h
        PATHS "${_openmw_ps3_lz4_prefix}/include"
        NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
    add_executable(openmw_ps3_lz4_probe
        Lz4Contract.cpp
        Lz4Contract.hpp)
    set_target_properties(openmw_ps3_lz4_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_lz4_probe)
    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_lz4_probe PROPERTIES SUFFIX ".elf")
        target_include_directories(openmw_ps3_lz4_probe BEFORE PRIVATE
            "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include")
        target_compile_definitions(openmw_ps3_lz4_probe PRIVATE
            __PSL1GHT__=1
            _GNU_SOURCE=1
            _POSIX_C_SOURCE=200809L)
        target_link_directories(openmw_ps3_lz4_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_lz4_probe PRIVATE rt lv2 m)
    else()
        target_compile_features(openmw_ps3_lz4_probe PRIVATE cxx_std_20)
        if(BUILD_TESTING)
            add_test(NAME lz4_contract COMMAND openmw_ps3_lz4_probe)
        endif()
    endif()
    target_compile_options(openmw_ps3_lz4_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_include_directories(openmw_ps3_lz4_probe SYSTEM PRIVATE
        "${OPENMW_PS3_LZ4_INCLUDE_DIR}")
    target_link_libraries(openmw_ps3_lz4_probe PRIVATE LZ4::lz4_static)
endif()

if(OPENMW_PS3_BUILD_PTHREAD_PROBE)
    add_executable(openmw_ps3_pthread_probe
        PthreadContract.c
        PthreadContract.h)
    set_target_properties(openmw_ps3_pthread_probe PROPERTIES
        OUTPUT_NAME openmw_ps3_pthread_probe)
    target_compile_features(openmw_ps3_pthread_probe PRIVATE c_std_11)
    target_compile_options(openmw_ps3_pthread_probe PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_compile_definitions(openmw_ps3_pthread_probe PRIVATE
        _POSIX_C_SOURCE=200809L)

    if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
        AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
        set_target_properties(openmw_ps3_pthread_probe PROPERTIES
            SUFFIX ".elf"
            C_EXTENSIONS ON)
        find_path(OPENMW_PS3_PTHREAD_INCLUDE_DIR NAMES pthread.h
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/include"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        find_library(OPENMW_PS3_PTHREAD_LIBRARY NAMES pthread
            PATHS "${PS3DEV_ROOT}/portlibs/ppu/lib"
            NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH REQUIRED)
        target_include_directories(openmw_ps3_pthread_probe SYSTEM BEFORE PRIVATE
            "${OPENMW_PS3_PTHREAD_INCLUDE_DIR}"
            "${PSL1GHT_ROOT}/ppu/include")
        target_compile_definitions(openmw_ps3_pthread_probe PRIVATE
            __PSL1GHT__=1
            INCLUDE_NP=1)
        target_link_directories(openmw_ps3_pthread_probe PRIVATE
            "${PSL1GHT_ROOT}/ppu/lib")
        target_link_libraries(openmw_ps3_pthread_probe PRIVATE
            "${OPENMW_PS3_PTHREAD_LIBRARY}"
            rt lv2 m)
    else()
        find_package(Threads REQUIRED)
        target_link_libraries(openmw_ps3_pthread_probe PRIVATE Threads::Threads)
        if(BUILD_TESTING)
            add_test(NAME pthread_contract COMMAND openmw_ps3_pthread_probe)
        endif()
    endif()
endif()
