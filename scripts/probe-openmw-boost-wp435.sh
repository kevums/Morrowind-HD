#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the exact OpenMW 0.51.0 source tree}"
: "${OPENMW_PS3_OSG_PLUGINS_PREFIX:?Set OPENMW_PS3_OSG_PLUGINS_PREFIX to the WP-430 Cell prefix}"
: "${OPENMW_PS3_BOOST_PREFIX:?Set OPENMW_PS3_BOOST_PREFIX to the WP-435 Cell prefix}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"

source_dir="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
osg_prefix="$(realpath "${OPENMW_PS3_OSG_PLUGINS_PREFIX}")"
boost_prefix="$(realpath "${OPENMW_PS3_BOOST_PREFIX}")"
mygui_enabled=false
openal_enabled=false
lua_enabled=false
sqlite_enabled=false
components_enabled=false
native_ui_enabled=false
game_shell_enabled=false
native_rsx_enabled=false
frame_lifecycle_enabled=false
work_package="WP-435"
default_work_root="${cache_home}/openmw-ps3/wp435-openmw-configure"
if [[ -n "${OPENMW_PS3_MYGUI_PREFIX:-}" ]]; then
    mygui_prefix="$(realpath "${OPENMW_PS3_MYGUI_PREFIX}")"
    export MYGUI_HOME="${mygui_prefix}"
    mygui_enabled=true
    work_package="WP-440"
    default_work_root="${cache_home}/openmw-ps3/wp440-openmw-configure"
fi
if [[ -n "${OPENMW_PS3_OPENAL_PREFIX:-}" ]]; then
    if [[ "${mygui_enabled}" != true ]]; then
        printf 'WP-445 requires OPENMW_PS3_MYGUI_PREFIX with OPENMW_PS3_OPENAL_PREFIX\n' >&2
        exit 2
    fi
    openal_prefix="$(realpath "${OPENMW_PS3_OPENAL_PREFIX}")"
    openal_enabled=true
    work_package="WP-445"
    default_work_root="${cache_home}/openmw-ps3/wp445-openmw-configure"
fi
if [[ -n "${OPENMW_PS3_LUA_PREFIX:-}" ]]; then
    if [[ "${openal_enabled}" != true ]]; then
        printf 'WP-450 requires OPENMW_PS3_OPENAL_PREFIX with OPENMW_PS3_LUA_PREFIX\n' >&2
        exit 2
    fi
    lua_prefix="$(realpath "${OPENMW_PS3_LUA_PREFIX}")"
    lua_enabled=true
    work_package="WP-450"
    default_work_root="${cache_home}/openmw-ps3/wp450-openmw-configure"
fi
if [[ -n "${OPENMW_PS3_SQLITE_PREFIX:-}" ]]; then
    if [[ "${lua_enabled}" != true ]]; then
        printf 'WP-455 requires OPENMW_PS3_LUA_PREFIX with OPENMW_PS3_SQLITE_PREFIX\n' >&2
        exit 2
    fi
    sqlite_prefix="$(realpath "${OPENMW_PS3_SQLITE_PREFIX}")"
    sqlite_enabled=true
    work_package="WP-455"
    default_work_root="${cache_home}/openmw-ps3/wp455-openmw-configure"
fi
if [[ "${OPENMW_PS3_COMPONENTS_WP460:-0}" == 1 ]]; then
    if [[ "${sqlite_enabled}" != true ]]; then
        printf 'WP-460 requires OPENMW_PS3_SQLITE_PREFIX and the cumulative dependency surface\n' >&2
        exit 2
    fi
    components_enabled=true
    work_package="WP-460"
    default_work_root="${cache_home}/openmw-ps3/wp460-openmw-components"
fi
if [[ "${OPENMW_PS3_NATIVE_UI_WP465:-0}" == 1 ]]; then
    if [[ "${components_enabled}" != true ]]; then
        printf 'WP-465 requires OPENMW_PS3_COMPONENTS_WP460 and the cumulative dependency surface\n' >&2
        exit 2
    fi
    native_ui_enabled=true
    work_package="WP-465"
    default_work_root="${cache_home}/openmw-ps3/wp465-openmw-components"
fi
if [[ "${OPENMW_PS3_GAME_SHELL_WP470:-0}" == 1 ]]; then
    if [[ "${native_ui_enabled}" != true ]]; then
        printf 'WP-470 requires OPENMW_PS3_NATIVE_UI_WP465 and the cumulative dependency surface\n' >&2
        exit 2
    fi
    game_shell_enabled=true
    work_package="WP-470"
    default_work_root="${cache_home}/openmw-ps3/wp470-openmw-game-shell"
fi
if [[ "${OPENMW_PS3_NATIVE_RSX_WP475:-0}" == 1 ]]; then
    if [[ "${game_shell_enabled}" != true ]]; then
        printf 'WP-475 requires OPENMW_PS3_GAME_SHELL_WP470 and the cumulative dependency surface\n' >&2
        exit 2
    fi
    : "${OPENMW_PS3_RSX_RUNTIME_LIBRARY:?Set OPENMW_PS3_RSX_RUNTIME_LIBRARY to the validated WP-475 archive}"
    rsx_runtime_library="$(realpath "${OPENMW_PS3_RSX_RUNTIME_LIBRARY}")"
    [[ -s "${rsx_runtime_library}" ]]
    native_rsx_enabled=true
    work_package="WP-475"
    default_work_root="${cache_home}/openmw-ps3/wp475-openmw-native-rsx"
fi
if [[ "${OPENMW_PS3_FRAME_LIFECYCLE_WP480:-0}" == 1 ]]; then
    if [[ "${native_rsx_enabled}" != true ]]; then
        printf 'WP-480 requires OPENMW_PS3_NATIVE_RSX_WP475 and the cumulative dependency surface\n' >&2
        exit 2
    fi
    : "${OPENMW_PS3_SDL2_EXTERNAL_RSX_PREFIX:?Set OPENMW_PS3_SDL2_EXTERNAL_RSX_PREFIX to the validated WP-480 prefix}"
    sdl2_external_prefix="$(realpath "${OPENMW_PS3_SDL2_EXTERNAL_RSX_PREFIX}")"
    sdl2_external_library="${sdl2_external_prefix}/lib/libSDL2.a"
    [[ -s "${sdl2_external_library}" ]]
    frame_lifecycle_enabled=true
    work_package="WP-480"
    default_work_root="${cache_home}/openmw-ps3/wp480-openmw-frame-lifecycle"
fi
work_root="${OPENMW_PS3_OPENMW_CONFIGURE_WORK_ROOT:-${default_work_root}}"
build_dir="${work_root}/build"
log="${work_root}/configure.log"
overlay="${root}/overlays/openmw-0.51.0/wp430-cell-static-osg-plugins.patch"
lua_overlay="${root}/overlays/openmw-0.51.0/wp450-cell-lua-runtime-contract.patch"
sqlite_overlay="${root}/overlays/openmw-0.51.0/wp455-cell-sqlite-runtime-contract.patch"
components_overlay="${root}/overlays/openmw-0.51.0/wp460-cell-engine-compile-surface.patch"
native_ui_overlay="${root}/overlays/openmw-0.51.0/wp465-native-mygui-rsx-bridge.patch"
game_shell_overlay="${root}/overlays/openmw-0.51.0/wp470-cell-openmw-game-shell.patch"
native_rsx_overlay="${root}/overlays/openmw-0.51.0/wp475-native-rsx-command-sink.patch"
frame_lifecycle_overlay="${root}/overlays/openmw-0.51.0/wp480-native-frame-lifecycle.patch"
expected_commit="f4bec41444214a7903bebd178389ca22ca13f646"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf '%s repository and configure work roots must not contain spaces:\n  %s\n  %s\n' \
        "${work_package}" "${root}" "${work_root}" >&2
    exit 2
fi
[[ "$(git -C "${source_dir}" rev-parse HEAD)" == "${expected_commit}" ]]
grep -Fq 'Found pinned Cell Bullet:' "${source_dir}/CMakeLists.txt"
if git -C "${source_dir}" apply --check "${overlay}" 2>/dev/null; then
    git -C "${source_dir}" apply "${overlay}"
elif git -C "${source_dir}" apply --reverse --check "${overlay}" 2>/dev/null; then
    :
else
    printf 'WP-430 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi
if [[ "${lua_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${lua_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${lua_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${lua_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-450 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${sqlite_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${sqlite_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${sqlite_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${sqlite_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-455 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${components_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${components_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${components_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${components_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-460 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${native_ui_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${native_ui_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${native_ui_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${native_ui_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-465 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${game_shell_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${game_shell_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${game_shell_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${game_shell_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-470 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${native_rsx_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${native_rsx_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${native_rsx_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${native_rsx_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-475 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi
if [[ "${frame_lifecycle_enabled}" == true ]]; then
    if git -C "${source_dir}" apply --check "${frame_lifecycle_overlay}" 2>/dev/null; then
        git -C "${source_dir}" apply "${frame_lifecycle_overlay}"
    elif git -C "${source_dir}" apply --reverse --check "${frame_lifecycle_overlay}" 2>/dev/null; then
        :
    else
        printf 'WP-480 OpenMW overlay is neither cleanly applicable nor already applied\n' >&2
        exit 1
    fi
fi

plugins=(bmp dds freetype jpeg osg png serializers_osg tga)
components=(ANIMATION DB GA FX PARTICLE TEXT UTIL SHADOW SIM VIEWER)
component_libs=(osgAnimation osgDB osgGA osgFX osgParticle osgText osgUtil osgShadow osgSim osgViewer)
for required in \
    "${boost_prefix}/include/boost/version.hpp" \
    "${boost_prefix}/lib/libboost_iostreams.a" \
    "${boost_prefix}/lib/libboost_program_options.a" \
    "${boost_prefix}/lib/cmake/Boost-1.75.0/BoostConfig.cmake" \
    "${boost_prefix}/lib/cmake/boost_headers-1.75.0/boost_headers-config.cmake" \
    "${boost_prefix}/lib/cmake/boost_iostreams-1.75.0/boost_iostreams-config.cmake" \
    "${boost_prefix}/lib/cmake/boost_program_options-1.75.0/boost_program_options-config.cmake" \
    "${osg_prefix}/include/osg/Version" \
    "${osg_prefix}/lib/libOpenThreads.a" \
    "${osg_prefix}/lib/libosgViewer.a"; do
    [[ -s "${required}" ]]
done
if [[ "${mygui_enabled}" == true ]]; then
    for required in \
        "${mygui_prefix}/include/MYGUI/MyGUI.h" \
        "${mygui_prefix}/include/MYGUI/MyGUI_Prerequest.h" \
        "${mygui_prefix}/lib/libMyGUIEngineStatic.a"; do
        [[ -s "${required}" ]]
    done
    grep -Fq '#define MYGUI_VERSION_MAJOR 3' \
        "${mygui_prefix}/include/MYGUI/MyGUI_Prerequest.h"
    grep -Fq '#define MYGUI_VERSION_MINOR 4' \
        "${mygui_prefix}/include/MYGUI/MyGUI_Prerequest.h"
    grep -Fq '#define MYGUI_VERSION_PATCH 3' \
        "${mygui_prefix}/include/MYGUI/MyGUI_Prerequest.h"
fi
if [[ "${openal_enabled}" == true ]]; then
    for required in \
        "${openal_prefix}/include/AL/al.h" \
        "${openal_prefix}/include/AL/alc.h" \
        "${openal_prefix}/include/AL/alext.h" \
        "${openal_prefix}/include/AL/efx.h" \
        "${openal_prefix}/lib/libopenal.a"; do
        [[ -s "${required}" ]]
    done
fi
if [[ "${lua_enabled}" == true ]]; then
    for required in \
        "${lua_prefix}/include/lua.h" \
        "${lua_prefix}/include/lauxlib.h" \
        "${lua_prefix}/include/lualib.h" \
        "${lua_prefix}/lib/liblua.a"; do
        [[ -s "${required}" ]]
    done
    grep -Eq '^#define LUA_VERSION_MAJOR[[:space:]]+"5"$' "${lua_prefix}/include/lua.h"
    grep -Eq '^#define LUA_VERSION_MINOR[[:space:]]+"4"$' "${lua_prefix}/include/lua.h"
    grep -Eq '^#define LUA_VERSION_RELEASE[[:space:]]+"8"$' "${lua_prefix}/include/lua.h"
fi
if [[ "${sqlite_enabled}" == true ]]; then
    for required in \
        "${sqlite_prefix}/include/sqlite3.h" \
        "${sqlite_prefix}/lib/libsqlite3.a"; do
        [[ -s "${required}" ]]
    done
    grep -Eq '^#define SQLITE_VERSION[[:space:]]+"3\.41\.1"$' \
        "${sqlite_prefix}/include/sqlite3.h"
    grep -Eq '^#define SQLITE_VERSION_NUMBER[[:space:]]+3041001$' \
        "${sqlite_prefix}/include/sqlite3.h"
fi
if [[ "${frame_lifecycle_enabled}" == true ]]; then
    for required in \
        "${sdl2_external_prefix}/include/SDL2/SDL.h" \
        "${sdl2_external_prefix}/lib/cmake/SDL2/sdl2-config.cmake" \
        "${sdl2_external_library}"; do
        [[ -s "${required}" ]]
    done
    if "${PS3DEV}/ppu/bin/ppu-nm" -u "${sdl2_external_library}" \
            | grep -E ' (rsxInit|videoConfigure|gcmSetDisplayBuffer|gcmSetFlip|gcmSetFlipMode|gcmSetWaitFlip|gcmGetFlipStatus|gcmResetFlipStatus|rsxFlushBuffer)$' \
            >/dev/null; then
        printf 'WP-480 SDL2 archive violates external RSX ownership\n' >&2
        exit 1
    fi
fi
for plugin in "${plugins[@]}"; do
    [[ -s "${osg_prefix}/lib/libosgdb_${plugin}.a" ]]
done

cache_root="${OPENMW_PS3_CACHE_ROOT:-${cache_home}/openmw-ps3}"
recast_dir="${OPENMW_PS3_RECAST_DIR:-${root}/build/wp360-ps3-prefix/lib/cmake/recastnavigation}"
lz4_prefix="${OPENMW_PS3_LZ4_PREFIX:-${root}/build/wp370-ps3-prefix}"
icu_root="${OPENMW_PS3_ICU_ROOT:-${cache_root}/wp405-script-clean}"
ffmpeg_prefix="${OPENMW_PS3_FFMPEG_PREFIX:-${cache_root}/wp410-ffmpeg-6.1.6/prefix-ppu}"
bullet_root="${OPENMW_PS3_BULLET_ROOT:-${cache_root}/wp415-bullet-3.17}"
export PKG_CONFIG_PATH="${ffmpeg_prefix}/lib/pkgconfig${PKG_CONFIG_PATH:+:${PKG_CONFIG_PATH}}"

osg_args=(
    "-DOSG_INCLUDE_DIR=${osg_prefix}/include"
    "-DOSG_LIBRARY_RELEASE=${osg_prefix}/lib/libosg.a"
    "-DOPENTHREADS_INCLUDE_DIR=${osg_prefix}/include"
    "-DOPENTHREADS_LIBRARY_RELEASE=${osg_prefix}/lib/libOpenThreads.a"
    "-DOSGPlugins_LIB_DIR=${osg_prefix}"
)
for plugin in "${plugins[@]}"; do
    osg_args+=(
        "-DOSGDB_${plugin^^}_LIBRARY_RELEASE=${osg_prefix}/lib/libosgdb_${plugin}.a"
    )
done
for index in "${!components[@]}"; do
    component="${components[index]}"
    library="${component_libs[index]}"
    osg_args+=(
        "-DOSG${component}_INCLUDE_DIR=${osg_prefix}/include"
        "-DOSG${component}_LIBRARY_RELEASE=${osg_prefix}/lib/lib${library}.a"
    )
done

mygui_args=()
if [[ "${mygui_enabled}" == true ]]; then
    mygui_args+=(
        "-DMyGUI_INCLUDE_DIR=${mygui_prefix}/include/MYGUI"
        "-DMyGUI_LIBRARY=${mygui_prefix}/lib/libMyGUIEngineStatic.a"
    )
fi

openal_args=()
if [[ "${openal_enabled}" == true ]]; then
    openal_args+=(
        "-DOPENAL_INCLUDE_DIR=${openal_prefix}/include"
        "-DOPENAL_LIBRARY=${openal_prefix}/lib/libopenal.a"
    )
fi

lua_args=()
if [[ "${lua_enabled}" == true ]]; then
    lua_args+=(
        "-DLUA_INCLUDE_DIR=${lua_prefix}/include"
        "-DLUA_LIBRARY=${lua_prefix}/lib/liblua.a"
        "-DOPENMW_PS3_LUA_RUNTIME_CONTRACT_PASSED=ON"
    )
    if [[ "${components_enabled}" != true ]]; then
        lua_args+=(
            "-DCMAKE_CXX_FLAGS=-D__PSL1GHT__=1 -include ${root}/overlays/lua-5.4.8/lua-ps3-cxx-limits.hpp"
        )
    fi
fi

sqlite_args=()
if [[ "${sqlite_enabled}" == true ]]; then
    sqlite_args+=(
        "-DSQLite3_INCLUDE_DIR=${sqlite_prefix}/include"
        "-DSQLite3_LIBRARY=${sqlite_prefix}/lib/libsqlite3.a"
        "-DOPENMW_PS3_SQLITE_RUNTIME_CONTRACT_PASSED=ON"
        "-DOPENMW_PS3_SQLITE_PTHREAD_INCLUDE_DIR=${cache_root}/wp395-final/pthread-prefix/include"
        "-DOPENMW_PS3_SQLITE_PTHREAD_LIBRARY=${cache_root}/wp395-final/pthread-prefix/lib/libpthread.a"
    )
fi

engine_args=()
if [[ "${components_enabled}" == true ]]; then
    khronos_include="${OPENMW_PS3_KHRONOS_INCLUDE_DIR:-${cache_root}/wp430-final/osg/khronos-headers}"
    icu_i18n_include="${OPENMW_PS3_ICU_I18N_INCLUDE_DIR:-${icu_root}/source/icu-release-70-1/icu4c/source/i18n}"
    gthread_library="${OPENMW_PS3_GTHREAD_LIBRARY:-${cache_root}/wp395-final/supplement/libopenmw_ps3_gthread.a}"
    for required in \
        "${khronos_include}/GL/glcorearb.h" \
        "${khronos_include}/KHR/khrplatform.h" \
        "${icu_i18n_include}/unicode/msgfmt.h" \
        "${gthread_library}" \
        "${root}/platform/ps3/toolchain/bits/gthr-default.h" \
        "${root}/platform/ps3/compat/bullet-memory/include/memory.h"; do
        [[ -s "${required}" ]]
    done
    if [[ "${native_ui_enabled}" == true ]]; then
        for required in \
            "${root}/platform/ps3/compat/newlib-cxx-math.hpp" \
            "${root}/platform/ps3/osg/OsgMyGuiBridge.cpp" \
            "${root}/platform/ps3/osg/OsgMyGuiBridge.hpp" \
            "${root}/platform/ps3/osg/OsgResourceLowering.cpp" \
            "${root}/platform/ps3/renderer/NativeUiBackendBinding.hpp"; do
            [[ -s "${required}" ]]
        done
    fi
    if [[ "${game_shell_enabled}" == true ]]; then
        for required in \
            "${root}/platform/ps3/compat/NewlibFilesystem.cpp" \
            "${root}/platform/ps3/compat/legacy-gl-state-tokens.hpp" \
            "${root}/platform/ps3/renderer/GameShellBootstrap.cpp" \
            "${root}/platform/ps3/renderer/GameShellBootstrap.hpp" \
            "${root}/platform/ps3/renderer/LegacyGlRsxBoundary.cpp" \
            "${root}/platform/ps3/renderer/LegacyGlRsxBoundary.hpp" \
            "${root}/platform/ps3/toolchain/al.h" \
            "${root}/platform/ps3/toolchain/alc.h"; do
            [[ -s "${required}" ]]
        done
    fi
    if [[ "${native_rsx_enabled}" == true ]]; then
        for required in \
            "${root}/platform/ps3/compat/LegacyGlAbi.hpp" \
            "${root}/platform/ps3/rsx/LegacyGlRsxCommandSink.cpp" \
            "${root}/platform/ps3/rsx/LegacyGlRsxCommandSink.hpp" \
            "${root}/platform/ps3/rsx/RsxRenderDevice.cpp" \
            "${rsx_runtime_library}"; do
            [[ -s "${required}" ]]
        done
        "${PS3DEV}/ppu/bin/ppu-nm" -C "${rsx_runtime_library}" \
            | grep -F 'LegacyGlRsxCommandSink::install()' >/dev/null
        engine_args+=(
            "-DOPENMW_PS3_RSX_RUNTIME_LIBRARY=${rsx_runtime_library}"
        )
    fi
    if [[ "${frame_lifecycle_enabled}" == true ]]; then
        for required in \
            "${root}/platform/ps3/renderer/NativeFrameLifecycle.hpp" \
            "${frame_lifecycle_overlay}"; do
            [[ -s "${required}" ]]
        done
        engine_args+=(
            "-DSDL2_DIR=${sdl2_external_prefix}/lib/cmake/SDL2"
            "-DOPENMW_PS3_SDL2_EXTERNAL_RSX_LIBRARY=${sdl2_external_library}"
        )
    fi
    engine_args+=(
        "-DOPENGL_INCLUDE_DIR=${khronos_include}"
        "-DOPENMW_PS3_KHRONOS_INCLUDE_DIR=${khronos_include}"
        "-DOPENMW_PS3_ICU_I18N_INCLUDE_DIR=${icu_i18n_include}"
        "-DOPENMW_PS3_GTHREAD_LIBRARY=${gthread_library}"
    )
fi

if [[ -e "${build_dir}/CMakeCache.txt" ]]; then
    printf '%s OpenMW configure build must be fresh: %s\n' \
        "${work_package}" "${build_dir}" >&2
    exit 2
fi
mkdir -p "${work_root}"
set +e
cmake -S "${source_dir}" -B "${build_dir}" -G Ninja \
    -C "${root}/config/cmake/openmw-ps3-minimal-runtime.cmake" \
    -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT=ON \
    -DOPENMW_PS3_OVERLAY_ROOT="${root}" \
    -DRecastNavigation_DIR="${recast_dir}" \
    -DLZ4_INCLUDE_DIR="${lz4_prefix}/include" \
    -DLZ4_LIBRARY="${lz4_prefix}/lib/liblz4.a" \
    -DICU_INCLUDE_DIR="${icu_root}/source/icu-release-70-1/icu4c/source/common" \
    -DICU_I18N_LIBRARY_RELEASE="${icu_root}/ppu/lib/libicui18n.a" \
    -DICU_UC_LIBRARY_RELEASE="${icu_root}/ppu/lib/libicuuc.a" \
    -DICU_DATA_LIBRARY_RELEASE="${icu_root}/ppu/stubdata/libicudata.a" \
    -DFFmpeg_AVFORMAT_INCLUDE_DIR="${ffmpeg_prefix}/include" \
    -DFFmpeg_AVFORMAT_LIBRARY="${ffmpeg_prefix}/lib/libavformat.a" \
    -DFFmpeg_AVCODEC_INCLUDE_DIR="${ffmpeg_prefix}/include" \
    -DFFmpeg_AVCODEC_LIBRARY="${ffmpeg_prefix}/lib/libavcodec.a" \
    -DFFmpeg_AVUTIL_INCLUDE_DIR="${ffmpeg_prefix}/include" \
    -DFFmpeg_AVUTIL_LIBRARY="${ffmpeg_prefix}/lib/libavutil.a" \
    -DFFmpeg_SWSCALE_INCLUDE_DIR="${ffmpeg_prefix}/include" \
    -DFFmpeg_SWSCALE_LIBRARY="${ffmpeg_prefix}/lib/libswscale.a" \
    -DFFmpeg_SWRESAMPLE_INCLUDE_DIR="${ffmpeg_prefix}/include" \
    -DFFmpeg_SWRESAMPLE_LIBRARY="${ffmpeg_prefix}/lib/libswresample.a" \
    -DBULLET_INCLUDE_DIR="${bullet_root}/source/bullet3-3.17/src" \
    -DBULLET_COLLISION_LIBRARY="${bullet_root}/build-ppu/src/BulletCollision/libBulletCollision.a" \
    -DBULLET_MATH_LIBRARY="${bullet_root}/build-ppu/src/LinearMath/libLinearMath.a" \
    -DBoost_DIR="${boost_prefix}/lib/cmake/Boost-1.75.0" \
    -Dboost_headers_DIR="${boost_prefix}/lib/cmake/boost_headers-1.75.0" \
    -Dboost_iostreams_DIR="${boost_prefix}/lib/cmake/boost_iostreams-1.75.0" \
    -Dboost_program_options_DIR="${boost_prefix}/lib/cmake/boost_program_options-1.75.0" \
    -DBoost_USE_STATIC_LIBS=ON \
    -DBoost_USE_STATIC_RUNTIME=ON \
    "${mygui_args[@]}" \
    "${openal_args[@]}" \
    "${lua_args[@]}" \
    "${sqlite_args[@]}" \
    "${engine_args[@]}" \
    "${osg_args[@]}" 2>&1 | tee "${log}"
configure_status="${PIPESTATUS[0]}"
set -e

if [[ "${sqlite_enabled}" == true ]]; then
    [[ "${configure_status}" -eq 0 ]]
else
    [[ "${configure_status}" -ne 0 ]]
fi
grep -Fq 'Found OpenSceneGraph:' "${log}"
grep -Fq 'Found OSGPlugins' "${log}"
if grep -Fq 'No suitable build variant has been found' "${log}" ||
        grep -Fq 'package configuration file provided by "boost_' "${log}"; then
    printf 'WP-435 configure did not clear the Boost package boundary\n' >&2
    exit 1
fi
for setting in \
    "Boost_DIR:UNINITIALIZED=${boost_prefix}/lib/cmake/Boost-1.75.0" \
    "Boost_USE_STATIC_RUNTIME:UNINITIALIZED=ON" \
    "boost_headers_DIR:UNINITIALIZED=${boost_prefix}/lib/cmake/boost_headers-1.75.0" \
    "boost_iostreams_DIR:UNINITIALIZED=${boost_prefix}/lib/cmake/boost_iostreams-1.75.0" \
    "boost_program_options_DIR:UNINITIALIZED=${boost_prefix}/lib/cmake/boost_program_options-1.75.0"; do
    grep -Fq "${setting}" "${build_dir}/CMakeCache.txt"
done

if [[ "${sqlite_enabled}" == true ]]; then
    grep -Fq 'Found MyGUI 3.4.3' "${log}"
    grep -Fq 'Found OpenAL:' "${log}"
    grep -Fq 'Found Lua:' "${log}"
    grep -Fq 'Lua custom allocator ABI links; runtime certified by WP-450' "${log}"
    grep -Fq 'Found SQLite3:' "${log}"
    grep -Fq 'SQLite3 native Cell VFS wired; runtime certified by WP-455' "${log}"
    if [[ "${components_enabled}" == true ]]; then
        grep -Fq 'Cell engine compile/runtime surface wired; WP-460 validation active' "${log}"
        if [[ "${native_ui_enabled}" == true ]]; then
            grep -Fq 'Native MyGUI/RSX bridge wired; WP-465 validation active' "${log}"
            if [[ "${game_shell_enabled}" == true ]]; then
                if [[ "${native_rsx_enabled}" == true ]]; then
                    if [[ "${frame_lifecycle_enabled}" == true ]]; then
                        grep -Fq 'Cell OpenMW native frame lifecycle wired; WP-480 validation active' "${log}"
                    else
                        grep -Fq 'Cell OpenMW native RSX command sink wired; WP-475 validation active' "${log}"
                    fi
                else
                    grep -Fq 'Cell OpenMW game shell wired; WP-470 validation active' "${log}"
                fi
            fi
        fi
    fi
    if grep -Fq 'Could NOT find SQLite3' "${log}"; then
        printf 'WP-455 configure did not clear the SQLite3 boundary\n' >&2
        exit 1
    fi
    for setting in \
        "SQLite3_INCLUDE_DIR:PATH=${sqlite_prefix}/include" \
        "SQLite3_LIBRARY:FILEPATH=${sqlite_prefix}/lib/libsqlite3.a" \
        'OPENMW_PS3_SQLITE_RUNTIME_CONTRACT_PASSED:UNINITIALIZED=ON' \
        "OPENMW_PS3_SQLITE_PTHREAD_INCLUDE_DIR:UNINITIALIZED=${cache_root}/wp395-final/pthread-prefix/include" \
        "OPENMW_PS3_SQLITE_PTHREAD_LIBRARY:UNINITIALIZED=${cache_root}/wp395-final/pthread-prefix/lib/libpthread.a" \
        'BINDIR:PATH=USRDIR' \
        'DATAROOTDIR:PATH=USRDIR' \
        'SYSCONFDIR:PATH=USRDIR' \
        'OPENMW_RESOURCE_FILES:PATH=USRDIR/resources'; do
        grep -Fq "${setting}" "${build_dir}/CMakeCache.txt"
    done
    if [[ "${components_enabled}" == true ]]; then
        grep -Fq -- '-std=gnu++20' "${build_dir}/build.ninja"
        grep -Fq -- '_GLIBCXX11_USE_C99_STDIO=1' "${build_dir}/build.ninja"
        if grep -Fq -- '/source/BEFORE' "${build_dir}/build.ninja"; then
            printf 'WP-460 generated a bogus include-directory token\n' >&2
            exit 1
        fi
        build_target=components
        component_log="${work_root}/components.log"
        if [[ "${game_shell_enabled}" == true ]]; then
            build_target=openmw
            component_log="${work_root}/game-shell.log"
        fi
        set +e
        cmake --build "${build_dir}" --target "${build_target}" \
            --parallel "${JOBS:-4}" 2>&1 | tee "${component_log}"
        component_status="${PIPESTATUS[0]}"
        set -e
        object_count="$(find "${build_dir}/components/CMakeFiles/components.dir" -type f -name '*.obj' | wc -l)"
        [[ -s "${build_dir}/components/libopenmw_ps3_sqlite_vfs.a" ]]
        if [[ "${native_ui_enabled}" == true ]]; then
            [[ "${component_status}" -eq 0 ]]
            if grep -Eq 'fatal error:|error:|undefined reference|collect2: error|ld returned' \
                    "${component_log}"; then
                printf 'WP-465 component build reported an error despite a zero status\n' >&2
                exit 1
            fi
            archive="${build_dir}/components/libcomponents.a"
            [[ -s "${archive}" ]]
            [[ "${object_count}" -ge 430 ]]
            archive_members="$("${PS3DEV}/ppu/bin/ppu-ar" t "${archive}" | wc -l)"
            [[ "${archive_members}" -eq "${object_count}" ]]
            grep -Fq 'OsgMyGuiBridge.cpp' "${build_dir}/build.ninja"
            grep -Fq 'OsgResourceLowering.cpp' "${build_dir}/build.ninja"
            grep -Fq 'newlib-cxx-math.hpp' "${build_dir}/build.ninja"
            if [[ "${game_shell_enabled}" == true ]]; then
                game_shell="${build_dir}/openmw"
                [[ -s "${game_shell}" ]]
                "${PS3DEV}/ppu/bin/ppu-readelf" -h "${game_shell}" \
                    | grep -Fq 'Machine:                           PowerPC64'
                "${PS3DEV}/ppu/bin/ppu-nm" -C "${game_shell}" \
                    | grep -F ' T OpenMWPS3::GameShell::begin()' >/dev/null
                "${PS3DEV}/ppu/bin/ppu-nm" -C "${game_shell}" \
                    | grep -F ' T OpenMWPS3::GameShell::end(int)' >/dev/null
                "${PS3DEV}/ppu/bin/ppu-nm" "${game_shell}" \
                    | grep -F ' T glClear' >/dev/null
                if [[ "${native_rsx_enabled}" == true ]]; then
                    "${PS3DEV}/ppu/bin/ppu-nm" -C "${game_shell}" \
                        | grep -F ' T OpenMWPS3::Rsx::LegacyGlRsxCommandSink::install()' >/dev/null
                    "${PS3DEV}/ppu/bin/ppu-nm" -C "${game_shell}" \
                        | grep -F ' T OpenMWPS3::Rsx::RsxRenderDevice::initialize()' >/dev/null
                    grep -Fq 'OPENMW_PS3_NATIVE_RSX_SINK=1' "${build_dir}/build.ninja"
                    if [[ "${frame_lifecycle_enabled}" == true ]]; then
                        "${PS3DEV}/ppu/bin/ppu-nm" -C "${game_shell}" \
                            | grep -F ' T OpenMWPS3::Rsx::RsxRenderDevice::beginFrame()' >/dev/null
                        grep -Fq 'OPENMW_PS3_NATIVE_FRAME_LIFECYCLE=1' "${build_dir}/build.ninja"
                        grep -Fq -- '-Wl,--no-toc-sort' "${build_dir}/build.ninja"
                        grep -Eq "^SDL2_DIR:(PATH|UNINITIALIZED)=${sdl2_external_prefix}/lib/cmake/SDL2$" \
                            "${build_dir}/CMakeCache.txt"
                        grep -Eq "^OPENMW_PS3_SDL2_EXTERNAL_RSX_LIBRARY:(FILEPATH|UNINITIALIZED)=${sdl2_external_library}$" \
                            "${build_dir}/CMakeCache.txt"
                        printf '%s\n' \
                            'WP-480 OpenMW native frame lifecycle passed:' \
                            "  source commit: ${expected_commit}" \
                            "  component objects: ${object_count}" \
                            "  archive members: ${archive_members}" \
                            "  RSX runtime: ${rsx_runtime_library}" \
                            "  SDL2 external-RSX runtime: ${sdl2_external_library}" \
                            "  linked executable: ${game_shell}" \
                            '  SDL preserves platform-service linkage without owning RSX or video configuration' \
                            '  OSG realizes without a desktop GL context and presents once per SDL swap' \
                            '  MyGUI native packets execute inside the explicit frame lifecycle' \
                            '  general OSG world-draw lowering remains the next boundary' \
                            "  configure log: ${log}" \
                            "  game-shell log: ${component_log}"
                    else
                        printf '%s\n' \
                        'WP-475 OpenMW native RSX command sink passed:' \
                        "  source commit: ${expected_commit}" \
                        "  component objects: ${object_count}" \
                        "  archive members: ${archive_members}" \
                        "  RSX runtime: ${rsx_runtime_library}" \
                        "  linked executable: ${game_shell}" \
                        '  native RSX device and bounded GL command sink initialize before OSG' \
                        '  viewport, scissor, clear, flush, and finish are native RSX commands' \
                        '  presentation remains a separate unimplemented game-shell boundary' \
                        "  configure log: ${log}" \
                        "  game-shell log: ${component_log}"
                    fi
                else
                    printf '%s\n' \
                        'WP-470 OpenMW Cell game shell passed:' \
                        "  source commit: ${expected_commit}" \
                        "  component objects: ${object_count}" \
                        "  archive members: ${archive_members}" \
                        "  linked executable: ${game_shell}" \
                        '  early runtime marker and fail-closed legacy GL boundary linked' \
                        '  complete selected OpenMW game target linked for Cell' \
                        '  next boundary: packaged main-entry evidence and native RSX command-sink installation' \
                        "  configure log: ${log}" \
                        "  game-shell log: ${component_log}"
                fi
            else
                printf '%s\n' \
                    'WP-465 OpenMW native UI component archive passed:' \
                    "  source commit: ${expected_commit}" \
                    "  component objects: ${object_count}" \
                    "  archive members: ${archive_members}" \
                    '  native MyGUI vertex, texture, blend, viewport, and scissor bridge compiled' \
                    '  complete selected OpenMW components archive linked for Cell' \
                    '  next boundary: link the first OpenMW game-shell executable around the native renderer' \
                    "  configure log: ${log}" \
                    "  component log: ${component_log}"
            fi
        else
            [[ "${component_status}" -ne 0 ]]
            grep -Fq 'components/myguiplatform/myguirendermanager.cpp' "${component_log}"
            grep -Fq "'glEnableClientState' was not declared" "${component_log}"
            grep -Fq "'glVertexPointer' was not declared" "${component_log}"
            if grep -Fq 'fatal error:' "${component_log}"; then
                printf 'WP-460 stopped at a missing header before the accepted renderer boundary\n' >&2
                exit 1
            fi
            if grep -F 'error:' "${component_log}" \
                | grep -Fv '/components/myguiplatform/myguirendermanager.cpp:' >/dev/null; then
                printf 'WP-460 encountered an error outside the accepted MyGUI renderer boundary\n' >&2
                exit 1
            fi
            if grep -Eq 'undefined reference|collect2: error|ld returned' "${component_log}"; then
                printf 'WP-460 reached an unexpected link failure\n' >&2
                exit 1
            fi
            [[ "${object_count}" -ge 300 ]]
            printf '%s\n' \
                'WP-460 OpenMW component compile boundary passed:' \
                "  source commit: ${expected_commit}" \
                "  compiled component objects before bounded stop: ${object_count}" \
                '  Cell gthread, pthread, SDK, Khronos, ICU, Lua, and Bullet surfaces accepted' \
                '  C++20 native extension and floating stdio behavior accepted' \
                '  next boundary: replace MyGUI desktop OpenGL client-state draws with native RSX UI packets' \
                "  configure log: ${log}" \
                "  component log: ${component_log}"
        fi
    else
        cmake --build "${build_dir}" --target openmw_ps3_sqlite_vfs \
            --parallel "${JOBS:-$(nproc)}"
        [[ -s "${build_dir}/components/libopenmw_ps3_sqlite_vfs.a" ]]
        printf '%s\n' \
            'WP-455 OpenMW configure boundary passed:' \
            "  source commit: ${expected_commit}" \
            '  SQLite3 3.41.1 headers and static runtime accepted for Cell' \
            '  native LV2 VFS and pinned pthread link surface wired into components' \
            '  complete OpenMW target graph generated with PS3 USRDIR staging paths' \
            '  next boundary: compile and link the generated OpenMW target graph' \
            "  configure log: ${log}"
    fi
elif [[ "${lua_enabled}" == true ]]; then
    grep -Fq 'Found MyGUI 3.4.3' "${log}"
    grep -Fq 'Found OpenAL:' "${log}"
    grep -Fq 'Found Lua:' "${log}"
    grep -Fq 'Lua custom allocator ABI links; runtime certified by WP-450' "${log}"
    grep -Fq 'Could NOT find SQLite3 (missing: SQLite3_INCLUDE_DIR SQLite3_LIBRARY)' "${log}"
    if grep -Fq 'Could NOT find Lua' "${log}"; then
        printf 'WP-450 configure did not clear the Lua boundary\n' >&2
        exit 1
    fi
    grep -Fq "LUA_INCLUDE_DIR:PATH=${lua_prefix}/include" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq "LUA_LIBRARY:FILEPATH=${lua_prefix}/lib/liblua.a" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq 'OPENMW_PS3_LUA_RUNTIME_CONTRACT_PASSED:UNINITIALIZED=ON' \
        "${build_dir}/CMakeCache.txt"
    printf '%s\n' \
        'WP-450 OpenMW configure boundary passed:' \
        "  source commit: ${expected_commit}" \
        '  standard Lua 5.4.8 headers and static runtime accepted for Cell' \
        '  custom allocator ABI linked and externally certified on RPCS3' \
        '  next blocker: SQLite3 development headers and static runtime for Cell' \
        "  configure log: ${log}"
elif [[ "${openal_enabled}" == true ]]; then
    grep -Fq 'Found MyGUI 3.4.3' "${log}"
    grep -Fq 'Found OpenAL:' "${log}"
    grep -Fq 'Could NOT find Lua' "${log}"
    if grep -Fq 'Could NOT find OpenAL' "${log}"; then
        printf 'WP-445 configure did not clear the OpenAL boundary\n' >&2
        exit 1
    fi
    grep -Fq "OPENAL_INCLUDE_DIR:PATH=${openal_prefix}/include" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq "OPENAL_LIBRARY:FILEPATH=${openal_prefix}/lib/libopenal.a" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq "ZLIB_LIBRARY_RELEASE:FILEPATH=${PS3DEV}/portlibs/ppu/lib/libz.a" \
        "${build_dir}/CMakeCache.txt"
    printf '%s\n' \
        'WP-445 OpenMW configure boundary passed:' \
        "  source commit: ${expected_commit}" \
        '  OpenAL Soft 1.23.1 headers and native Cell runtime accepted' \
        '  pinned Cell zlib accepted by the next dependency check' \
        '  next blocker: Lua development headers and runtime for Cell' \
        "  configure log: ${log}"
elif [[ "${mygui_enabled}" == true ]]; then
    grep -Fq 'Found MyGUI 3.4.3' "${log}"
    grep -Fq 'Could NOT find OpenAL' "${log}"
    if grep -Fq 'We could not find development headers for MyGUI' "${log}"; then
        printf 'WP-440 configure did not clear the MyGUI boundary\n' >&2
        exit 1
    fi
    grep -Fq "MyGUI_INCLUDE_DIR:PATH=${mygui_prefix}/include/MYGUI" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq "MyGUI_LIBRARY:FILEPATH=${mygui_prefix}/lib/libMyGUIEngineStatic.a" \
        "${build_dir}/CMakeCache.txt"
    grep -Fq "SDL2_DIR:PATH=${PS3DEV}/portlibs/ppu/lib/cmake/SDL2" \
        "${build_dir}/CMakeCache.txt"
    printf '%s\n' \
        'WP-440 OpenMW configure boundary passed:' \
        "  source commit: ${expected_commit}" \
        '  MyGUI 3.4.3 headers and static engine accepted for Cell' \
        '  SDL2 2.31.0 package accepted from the pinned portlibs' \
        '  next blocker: OpenAL development headers and runtime for Cell' \
        "  configure log: ${log}"
else
    grep -Fq 'We could not find development headers for MyGUI' "${log}"
    printf '%s\n' \
        'WP-435 OpenMW configure boundary passed:' \
        "  source commit: ${expected_commit}" \
        '  Boost 1.75.0 iostreams and program_options packages accepted for Cell' \
        '  static C++ runtime variant selected' \
        '  next blocker: MyGUI development headers and static runtime for Cell' \
        "  configure log: ${log}"
fi
