#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the exact OpenMW 0.51.0 source tree}"
: "${OPENMW_PS3_OSG_COMPONENTS_PREFIX:?Set OPENMW_PS3_OSG_COMPONENTS_PREFIX to the WP-425 Cell prefix}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

source_dir="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
osg_prefix="$(realpath "${OPENMW_PS3_OSG_COMPONENTS_PREFIX}")"
work_root="${OPENMW_PS3_OPENMW_CONFIGURE_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp425-openmw-configure}"
build_dir="${work_root}/build"
log="${work_root}/configure.log"
expected_commit="f4bec41444214a7903bebd178389ca22ca13f646"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-425 OpenMW configure work root must not contain spaces: %s\n' \
        "${work_root}" >&2
    exit 2
fi
[[ "$(git -C "${source_dir}" rev-parse HEAD)" == "${expected_commit}" ]]
grep -Fq 'option(OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT' \
    "${source_dir}/CMakeLists.txt"
grep -Fq 'Found pinned Cell Bullet:' "${source_dir}/CMakeLists.txt"
for required in \
    "${osg_prefix}/include/osg/Version" \
    "${osg_prefix}/lib/libOpenThreads.a" \
    "${osg_prefix}/lib/libosgViewer.a"; do
    [[ -s "${required}" ]]
done

cache_root="${OPENMW_PS3_CACHE_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3}"
recast_dir="${OPENMW_PS3_RECAST_DIR:-${root}/build/wp360-ps3-prefix/lib/cmake/recastnavigation}"
lz4_prefix="${OPENMW_PS3_LZ4_PREFIX:-${root}/build/wp370-ps3-prefix}"
icu_root="${OPENMW_PS3_ICU_ROOT:-${cache_root}/wp405-script-clean}"
ffmpeg_prefix="${OPENMW_PS3_FFMPEG_PREFIX:-${cache_root}/wp410-ffmpeg-6.1.6/prefix-ppu}"
bullet_root="${OPENMW_PS3_BULLET_ROOT:-${cache_root}/wp415-bullet-3.17}"
export PKG_CONFIG_PATH="${ffmpeg_prefix}/lib/pkgconfig${PKG_CONFIG_PATH:+:${PKG_CONFIG_PATH}}"

components=(ANIMATION DB GA FX PARTICLE TEXT UTIL SHADOW SIM VIEWER)
component_libs=(osgAnimation osgDB osgGA osgFX osgParticle osgText osgUtil osgShadow osgSim osgViewer)
osg_args=(
    "-DOSG_INCLUDE_DIR=${osg_prefix}/include"
    "-DOSG_LIBRARY_RELEASE=${osg_prefix}/lib/libosg.a"
    "-DOPENTHREADS_INCLUDE_DIR=${osg_prefix}/include"
    "-DOPENTHREADS_LIBRARY_RELEASE=${osg_prefix}/lib/libOpenThreads.a"
)
for index in "${!components[@]}"; do
    component="${components[index]}"
    library="${component_libs[index]}"
    osg_args+=(
        "-DOSG${component}_INCLUDE_DIR=${osg_prefix}/include"
        "-DOSG${component}_LIBRARY_RELEASE=${osg_prefix}/lib/lib${library}.a"
    )
done

if [[ -e "${build_dir}/CMakeCache.txt" ]]; then
    printf 'WP-425 OpenMW configure build must be fresh: %s\n' "${build_dir}" >&2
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
    "${osg_args[@]}" 2>&1 | tee "${log}"
configure_status="${PIPESTATUS[0]}"
set -e

# WP-425 intentionally stops at the next dependency, proving that the exact
# OpenMW OSG component discovery step itself is no longer the blocker.
[[ "${configure_status}" -ne 0 ]]
grep -Fq 'Found OpenSceneGraph:' "${log}"
for library in "${component_libs[@]}"; do
    grep -Fq "Found ${library}: ${osg_prefix}/lib/lib${library}.a" "${log}"
done
grep -Fq 'REQUIRED PACKAGE NOT FOUND' "${log}"
plugins=(bmp dae dds freetype jpeg osg png serializers_osg tga)
for plugin in "${plugins[@]}"; do
    grep -Fq "OSGPlugins_osgdb_${plugin}_LIBRARY=<not found>" "${log}"
done

printf '%s\n' \
    'WP-425 OpenMW configure boundary passed:' \
    "  source commit: ${expected_commit}" \
    '  OpenMW found OSG 3.6.5 plus every required component' \
    '  next blocker: exact static OSG database plugins' \
    "  configure log: ${log}"
